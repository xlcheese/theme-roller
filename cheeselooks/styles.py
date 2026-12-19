"""Styles: how edges are drawn (docs/dev/design-spec.md, section 6).

A style is a TOML file with named *edges* (border + layers of highlight,
shade, inner shadow, drop shadow, rings) and a *widgets* table that says
which edge each widget uses in each state. Colors are palette token names,
"white"/"black", or #RRGGBB. Alpha values are written for Depth 50; the
Depth slider scales them (Depth 100 doubles them, Depth 0 makes any style flat).
"""

from __future__ import annotations

import copy
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import palette as pal

LAYER_KINDS = ("highlight", "sides", "left", "right", "shade", "inner", "recess", "shadow", "ring", "outline")
# Cinnamon (St) allows one box-shadow: keep the first layer present in this order.
ST_PRIORITY = ("highlight", "shadow", "shade", "inner", "ring", "outline")
LAYER_KEYS = {"x", "y", "blur", "spread", "width", "color", "alpha", "alpha_dark", "grow", "inset", "adaptive",
              "light", "light_alpha", "light_alpha_dark"}     # light*: recess only
# Layers drawn on the widget's own surface. Their strength adapts to that surface
# (see _adapt), so one line in a style looks alike on light and dark buttons.
SURFACE_LAYERS = ("highlight", "sides", "left", "right", "shade", "inner")
# The surface each widget sits on at rest (palette names).
WIDGET_FACE = {
    "button": "button", "suggested": "accent", "destructive": "destructive", "linked": "button",
    "toolbar_button": "header", "title_button": "header",
    "close_button": "header", "entry": "base", "combo": "button", "tab": "header",
    "menu_item": "menu_bg", "menubar_item": "header", "panel_button": "pb_rest",
    "sidebar_row": "sidebar",
    "check": "base", "switch": "trough", "scrollbar": "scroll_slider",
}
EDGE_KEYS = {"border", *LAYER_KINDS}

WIDGETS = (
    "button", "suggested", "destructive", "linked", "toolbar_button", "title_button", "close_button",
    "entry", "combo", "tab", "menu_item", "menubar_item", "panel_button",
    "sidebar_row", "check", "switch", "scrollbar",
)
STATES = ("rest", "hover", "pressed", "focus")
WIDGET_KEYS = {
    "like", "edge", "hover_edge", "pressed_edge", "focus_edge", "border",
    "hover_color", "tab_kind", "active_marker", "hover_border",
    "color", "selected_color", "selected_border", "padding", "spacing", "hover_fg", "selected_fg",
    "pressed_color",
}
# keys only some widgets use so far (others accept them but ignore them)
WIDGET_ONLY_KEYS = {"color": ("button", "panel_button", "scrollbar"), "selected_color": ("panel_button", "menu_item", "tab", "sidebar_row"),
                    "pressed_color": ("scrollbar",),
                    "selected_border": ("panel_button", "sidebar_row"), "padding": ("panel_button",),
                    "spacing": ("panel_button",),
                    "hover_fg": ("menu_item", "menubar_item", "tab", "sidebar_row"),
                    "selected_fg": ("panel_button", "tab", "sidebar_row")}
# a text color belongs to its face: a widget that sets its own face doesn't
# inherit the text color of the widget it is "like"
FACE_FG = {"hover_color": "hover_fg", "selected_color": "selected_fg", "pressed_color": "pressed_fg"}
PADDING_RANGE = (0, 24)   # px, left and right
SPACING_RANGE = (0, 12)   # px between window-list buttons
TAB_KINDS = ("boxed", "open", "pills", "claude")
# [panel]: the panel's own colors (opacity is a user setting; a style suggests
# it with [defaults] panel_opacity)
PANEL_KEYS = ("color",
              # the Cinnamon main menu's selected category (default Mint-Y's grey,
              # mix(menu_bg, text, 0.123); "accent" for an accent selection)
              "menu_category",
              # the main menu's hover (apps, categories, the favorites column) and
              # its text (default: a step toward the text color, Hover strength;
              # text picked to read on it)
              "menu_hover", "menu_hover_fg",
              # the favorites column's hover (default: menu_hover moved by as much
              # as the column is darker than the menu, so it reads alike there)
              "menu_fav_hover",
              # edges around the main menu's hovered item and its selected
              # category (an edge name; only the border is drawn, as a 1px line
              # inside the item, so nothing moves), default flat
              "menu_hover_edge", "menu_category_edge",
              # true: the main menu's hovers and selected category are as
              # see-through as the menu itself (Menu opacity)
              "menu_see_through",
              # the panel bar's own shape: "smooth" (default) or "inverted", with
              # inverted's settings (Cinnamon draws two colours, so it's
              # approximated: a soft glow from the top edge, the gradient turned
              # over, a 1px line along the bottom)
              "gradient_shape", *pal.INVERTED_DEFAULTS,
              # the main menu's hovered items (apps, categories, favorites):
              # "smooth" (default) or "inverted", as the panel bar, with the
              # same inverted settings
              "menu_hover_shape",
              # the Cinnamon menus' background (the main menu, applet and
              # right-click menus); the favorites column, sidebar and hovers keep
              # their steps from it. Apps' own menus: [palette] menu
              "menu_bg")
PANEL_SHAPES = ("smooth", "inverted")
PANEL_EDGE_KEYS = ("menu_hover_edge", "menu_category_edge")
# [palette]: the surfaces a style can work out in its own way, from your colors
# (expressions such as "darker(bg, 0.26)"; a fixed #RRGGBB isn't allowed, it
# wouldn't follow the color choosers). base: fields, lists and pages; header:
# menu bars, toolbars and the title bar (unless Window Borders sets one);
# sidebar: sidebars; menu: apps' menus and popovers (File, Edit, right-click
# menus; default: base, as Mint-Y). Everything worked out from them follows.
PALETTE_KEYS = ("base", "header", "sidebar", "menu")
# [notification]: Cinnamon's notification popups. kind: "line" (an accent line
# along the top, Mint-Y's look), "flat" (no accent) or "bordered" (a thin
# border all round); color: the line / border color (default accent).
NOTIFICATION_KINDS = ("line", "flat", "bordered")
NOTIFICATION_KEYS = ("kind", "color")
# [title_bar]: the 1px light line along the top of header bars, as white at
# this alpha (0 = none); highlight_dark on dark title bars (light title text)
# color / text / border: the title bar's own colours, worked out from yours
# (expressions such as "darker(accent, 0.1)"; a fixed #RRGGBB isn't allowed,
# it wouldn't follow the color choosers). They're what Window Borders' colours
# follow while on "Follow theme"; a colour you pick there wins. Left out: the
# theme's header, text and strong border. text left out with color set: white
# or the theme's text, whichever reads (pal.text_on). border can name
# "title_bar" (the bar's colour, as worked out).
# bottom_line: a 1px line along the title bar's bottom, where it meets the
# menu bar or toolbar (left out: none on window managers' title bars, which
# blend into what's under them; header bars keep their dividers line). Can
# name "title_bar". Unfocused, faded toward the bar by Unfocused depth.
TITLE_BAR_COLORS = ("color", "text", "border", "bottom_line")
TITLE_BAR_KEYS = {"highlight": 0.15, "highlight_dark": 0.08,
                  # the title bar's own gradient shape (smooth unless set; the
                  # style's gradient_shape doesn't apply to title bars)
                  "gradient_shape": "smooth", "split_step": 0.4, "glass_return": 0.4,
                  **pal.INVERTED_DEFAULTS}
# [focus_ring]: color, the keyboard focus ring's colour worked out from yours
# (an expression, as [palette]). It's what Details' Focus ring colour follows
# until you pick one; left out, your text at 25% (Mint-Y's quiet ring).
FOCUS_RING_KEYS = ("color",)
# [title_buttons]: the window buttons' colours. color / hover_color /
# pressed_color / border / hover_border / glyph are for the button styles that
# draw the style's own button (xl-Cheeselooks, Linked, Classic); close_hover is
# for every button style: "accent" (default), "hover" (as the other buttons) or
# a colour. Colours are read against the theme's palette (the window's colours,
# not the title bar's), so "button" is the theme's usual button face.
TITLE_BUTTON_KEYS = ("color", "hover_color", "pressed_color", "border", "hover_border", "glyph",
                     "close_hover")
# Settings a style can suggest in [defaults] (applied when the style is picked
# and on a fresh install). Panel and menu values are optional: left out, the
# panel and menus follow Global.
DEFAULT_KEYS: dict[str, Any] = {
    "roundness": (0, 100), "gradient": (0, 100), "depth": (0, 100), "unfocused_depth": (0, 100),
    "panel_roundness": (0, 100), "panel_gradient": (0, 100),
    "menu_roundness": (0, 100), "menu_item_roundness": (0, 100),
    "menu_gradient": (0, 100),          # ignored: menus follow Global's gradient
    "panel_opacity": (30, 100), "menu_opacity": (30, 100), "notification_opacity": (30, 100),
    "panel_label_weight": None,
}
DEFAULT_ADAPT_STRENGTH = 0.6
ACTIVE_MARKERS = ("none", "line", "glow")

# Fallbacks used for anything a style leaves out.
BUILTIN_EDGES: dict[str, dict[str, Any]] = {
    "flat": {"border": "none"},
    "raised": {
        "border": "border_strong",
        "highlight": {"y": 1, "color": "white", "alpha": 0.60, "alpha_dark": 0.07},
        "shade": {"y": -1, "color": "black", "alpha": 0.07, "alpha_dark": 0.20},
        "shadow": {"y": 1, "blur": 2, "color": "black", "alpha": 0.10, "alpha_dark": 0.30},
    },
    "raised_hover": {
        "border": "border_hover",
        "highlight": {"y": 1, "color": "white", "alpha": 0.60, "alpha_dark": 0.07},
        "shade": {"y": -1, "color": "black", "alpha": 0.07, "alpha_dark": 0.20},
        "shadow": {"y": 1, "blur": 2, "color": "black", "alpha": 0.10, "alpha_dark": 0.30},
    },
    "sunken": {
        "border": "border_strong",
        "inner": {"y": 1, "blur": 2, "color": "black", "alpha": 0.10, "alpha_dark": 0.30},
    },
    "focus": {
        "border": "accent",
        "ring": {"width": 1, "color": "accent", "alpha": 1.0},
        "inner": {"y": 1, "blur": 2, "color": "black", "alpha": 0.10, "alpha_dark": 0.30},
    },
}

BUILTIN_WIDGETS: dict[str, dict[str, Any]] = {
    "button": {"edge": "raised", "hover_edge": "raised_hover", "pressed_edge": "sunken",
               "focus_edge": "raised", "hover_color": "button_hover"},
    "suggested": {"like": "button", "hover_color": "accent_hover"},
    "destructive": {"like": "button", "hover_color": "destructive"},
    # joined button groups (path bars, stack switchers, spin buttons); inner
    # layers only, never a drop shadow, so neighbours don't overlap
    "linked": {"like": "button"},
    "toolbar_button": {"edge": "flat", "hover_edge": "raised_hover", "pressed_edge": "sunken",
                       "focus_edge": "flat", "hover_color": "flat_hover"},
    "title_button": {"like": "toolbar_button"},
    "close_button": {"like": "title_button", "hover_color": "accent"},
    "entry": {"edge": "sunken", "hover_edge": "sunken", "pressed_edge": "sunken", "focus_edge": "focus"},
    "combo": {"like": "button"},
    # tabs take their look from the buttons (see tabs.py); a style only picks the shape
    "tab": {"like": "toolbar_button", "tab_kind": "boxed", "active_marker": "none"},
    "menu_item": {"edge": "flat", "hover_edge": "flat", "pressed_edge": "flat", "focus_edge": "flat",
                  "hover_color": "menu_hover"},
    "menubar_item": {"like": "menu_item", "hover_color": "menubar_hover"},
    # panel window-list buttons, launchers and applets; "selected" is the
    # focused window's button
    "panel_button": {"edge": "raised", "hover_edge": "raised", "pressed_edge": "sunken",
                     "focus_edge": "raised", "color": "pb_rest", "hover_color": "pb_hover",
                     "selected_color": "pb_focus", "selected_border": "accent_press",
                     "active_marker": "none", "padding": 4, "spacing": 2},
    # sidebar rows (Nemo, file dialogs, settings-style sidebars): the theme's
    # sidebar hover and selection unless the style sets hover_color /
    # selected_color (and hover_fg / selected_fg); hover_edge and selected_border
    # are drawn as a 1px line inside the row
    "sidebar_row": {"edge": "flat", "hover_edge": "flat", "pressed_edge": "flat", "focus_edge": "flat"},
    "check": {"edge": "sunken", "hover_edge": "sunken", "pressed_edge": "sunken", "focus_edge": "focus"},
    "switch": {"like": "check"},
    # scrollbar thumb: colors only (no edges); border, if set, is a 1px outline
    "scrollbar": {"edge": "flat", "hover_edge": "flat", "pressed_edge": "flat", "focus_edge": "flat",
                  "color": "scroll_slider", "hover_color": "scroll_hover", "pressed_color": "accent_press"},
}


class StyleError(ValueError):
    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass
class Style:
    name: str
    path: Path | None
    author: str = ""
    description: str = ""
    defaults: dict[str, Any] = field(default_factory=dict)
    adapt_strength: float = DEFAULT_ADAPT_STRENGTH
    gradient_shape: str = "smooth"     # "smooth", "split" (glossy) or "glass" (see palette.gradient_css)
    split_step: float = 0.4
    glass_return: float = 0.4
    inverted_edge: float = 0.10        # inverted: how far each edge reaches in (0-0.5)
    inverted_glow: float = 0.6         # inverted: how bright the top edge is (0-1)
    inverted_shade: float = 0.35       # inverted: how dark the bottom edge is (0-1)
    edges: dict[str, dict[str, Any]] = field(default_factory=dict)
    widgets: dict[str, dict[str, Any]] = field(default_factory=dict)
    panel: dict[str, Any] = field(default_factory=dict)
    notification: dict[str, Any] = field(default_factory=dict)
    title_bar: dict[str, Any] = field(default_factory=dict)
    title_buttons: dict[str, Any] = field(default_factory=dict)
    focus_ring: dict[str, Any] = field(default_factory=dict)
    palette: dict[str, str] = field(default_factory=dict)
    dividers: str = ""                 # the lines between sections ("" = as Mint-Y: mixed toward the text)
    spin_gap: int = 0                  # px between a spin button's field and its − + (0 = joined, Mint-Y)
    extra_css: str = ""
    warnings: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------
# Loading and checking
# --------------------------------------------------------------------------

def _is_color_ref(value: Any, palette_names: set[str]) -> bool:
    """A palette color name, #RRGGBB, 'none', or an expression such as
    "darker(border_strong, 0.1)" or "mix(border_strong, text, 0.2)"."""
    if not isinstance(value, str):
        return False
    if value in palette_names or pal.is_hex(value) or value in ("none", "transparent"):
        return True
    if "(" in value:
        from . import render
        try:
            sample = pal.derive("#FA8562", "#F5F5F5", "#303030")
            # names a section adds to the palette (title_bar.border: "title_bar")
            sample.update({n: "#808080" for n in palette_names if n not in sample})
            result = render.evaluate(value, sample)
        except Exception:
            return False
        return pal.is_hex(result)
    return False


def check(data: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for raw style data."""
    errors: list[str] = []
    warnings: list[str] = []
    names = set(pal.derive("#FA8562", "#F0F0F0", "#303030"))

    if not isinstance(data.get("name"), str) or not data["name"].strip():
        errors.append("'name' is required and must be text")
    elif len(data["name"]) > 40:
        warnings.append(f"'name' is {len(data['name'])} characters; up to 40 fit the settings app's "
                        "Style list (longer names are cut off there)")
    for key in data:
        if key not in ("name", "author", "description", "defaults", "edges", "widgets", "panel", "notification",
                       "title_bar", "title_buttons", "palette", "dividers", "spin_gap", "focus_ring",
                       "adapt_strength", "gradient_shape", "split_step", "glass_return",
                       *pal.INVERTED_DEFAULTS):
            warnings.append(f"unknown top-level key '{key}' is ignored")

    shape = data.get("gradient_shape", "smooth")
    if shape not in pal.GRADIENT_SHAPES:
        errors.append(f"gradient_shape must be one of {', '.join(pal.GRADIENT_SHAPES)} (got {shape!r})")
    step = data.get("split_step", 0.4)
    if isinstance(step, bool) or not isinstance(step, (int, float)) or not 0 <= step <= 1:
        errors.append("split_step must be a number from 0 (smooth) to 1 (strongest step)")
    elif "split_step" in data and shape not in ("split", "glass"):
        warnings.append("split_step only matters with gradient_shape = \"split\" or \"glass\"")
    ret = data.get("glass_return", 0.4)
    if isinstance(ret, bool) or not isinstance(ret, (int, float)) or not 0 <= ret <= 1:
        errors.append("glass_return must be a number from 0 (no return) to 1 (back to the top color)")
    elif "glass_return" in data and shape != "glass":
        warnings.append("glass_return only matters with gradient_shape = \"glass\"")
    for key, hi, what in (("inverted_edge", 0.5, "how far each edge reaches in"),
                          ("inverted_glow", 1, "how bright the top edge is"),
                          ("inverted_shade", 1, "how dark the bottom edge is")):
        v = data.get(key, pal.INVERTED_DEFAULTS[key])
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= hi:
            errors.append(f"{key} must be a number from 0 to {hi:g} ({what})")
        elif key in data and shape != "inverted":
            warnings.append(f"{key} only matters with gradient_shape = \"inverted\"")

    a = data.get("adapt_strength", DEFAULT_ADAPT_STRENGTH)
    if isinstance(a, bool) or not isinstance(a, (int, float)) or not 0 <= a <= 1:
        errors.append("adapt_strength must be a number from 0 (no adapting) to 1 (full)")

    panel = data.get("panel", {})
    if not isinstance(panel, dict):
        errors.append("'panel' must be a table")
    else:
        for k, v in panel.items():
            if k not in PANEL_KEYS:
                warnings.append(f"panel.{k} is not a known panel setting and is ignored "
                                f"(known: {', '.join(PANEL_KEYS)})")
            elif k == "menu_see_through":
                if not isinstance(v, bool):
                    errors.append(f"panel.menu_see_through must be true or false (got {v!r})")
            elif k in PANEL_EDGE_KEYS:
                pass                                   # checked with the edges, below
            elif k in ("gradient_shape", "menu_hover_shape"):
                if v not in PANEL_SHAPES:
                    errors.append(f"panel.{k} must be one of {', '.join(PANEL_SHAPES)} (got {v!r})")
            elif k in pal.INVERTED_DEFAULTS:
                hi = 0.5 if k == "inverted_edge" else 1
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= hi:
                    errors.append(f"panel.{k} must be a number from 0 to {hi:g}")
                elif "inverted" not in (panel.get("gradient_shape"), panel.get("menu_hover_shape")):
                    warnings.append(f"panel.{k} only matters with panel.gradient_shape or "
                                    f"panel.menu_hover_shape = \"inverted\"")
            elif not _is_color_ref(v, names):
                errors.append(f"panel.{k} must be a palette color name or #RRGGBB (got {v!r})")

    # [palette]: surfaces worked out from your colors in another way than the
    # usual (expressions only, so they follow the color choosers)
    palette_sec = data.get("palette", {})
    if not isinstance(palette_sec, dict):
        errors.append("'palette' must be a table")
    else:
        for k, v in palette_sec.items():
            if k not in PALETTE_KEYS:
                warnings.append(f"palette.{k} is not a surface a style can set and is ignored "
                                f"(known: {', '.join(PALETTE_KEYS)})")
            elif not isinstance(v, str) or v.strip().startswith("#") or not _is_color_ref(v, names):
                errors.append(f"palette.{k} must be worked out from your colors, e.g. \"darker(bg, 0.2)\" "
                              f"or \"bg\", not a fixed color (got {v!r}): a fixed one wouldn't follow "
                              f"the color choosers")

    notification = data.get("notification", {})
    if not isinstance(notification, dict):
        errors.append("'notification' must be a table")
    else:
        for k, v in notification.items():
            if k not in NOTIFICATION_KEYS:
                warnings.append(f"notification.{k} is not a known notification setting and is ignored "
                                f"(known: {', '.join(NOTIFICATION_KEYS)})")
            elif k == "kind" and v not in NOTIFICATION_KINDS:
                errors.append(f"notification.kind must be one of {', '.join(NOTIFICATION_KINDS)} (got {v!r})")
            elif k == "color" and not _is_color_ref(v, names):
                errors.append(f"notification.color must be a palette color name or #RRGGBB (got {v!r})")

    title_bar = data.get("title_bar", {})
    if not isinstance(title_bar, dict):
        errors.append("'title_bar' must be a table")
    else:
        for k, v in title_bar.items():
            if k not in TITLE_BAR_KEYS and k not in TITLE_BAR_COLORS:
                warnings.append(f"title_bar.{k} is not a known title bar setting and is ignored "
                                f"(known: {', '.join((*TITLE_BAR_COLORS, *TITLE_BAR_KEYS))})")
            elif k in TITLE_BAR_COLORS:
                ok = isinstance(v, str) and not v.strip().startswith("#") and \
                    _is_color_ref(v, names | ({"title_bar"} if k in ("border", "bottom_line") else set())) and \
                    v not in ("none", "transparent")
                if not ok:
                    errors.append(f"title_bar.{k} must be worked out from your colors, e.g. "
                                  f"\"darker(accent, 0.1)\" or \"accent\", not a fixed color (got {v!r}): "
                                  f"a fixed one wouldn't follow the color choosers")
            elif k == "gradient_shape":
                if v not in pal.GRADIENT_SHAPES:
                    errors.append(f"title_bar.gradient_shape must be one of {', '.join(pal.GRADIENT_SHAPES)}")
            elif isinstance(v, bool) or not isinstance(v, (int, float)) or \
                    not 0 <= v <= (0.5 if k == "inverted_edge" else 1):
                errors.append(f"title_bar.{k} must be a number from 0 to {0.5 if k == 'inverted_edge' else 1:g}")

    focus_ring = data.get("focus_ring", {})
    if not isinstance(focus_ring, dict):
        errors.append("'focus_ring' must be a table")
    else:
        for k, v in focus_ring.items():
            if k not in FOCUS_RING_KEYS:
                warnings.append(f"focus_ring.{k} is not a known focus ring setting and is ignored "
                                f"(known: {', '.join(FOCUS_RING_KEYS)})")
            elif not isinstance(v, str) or v.strip().startswith("#") or not _is_color_ref(v, names) \
                    or v in ("none", "transparent"):
                errors.append(f"focus_ring.color must be worked out from your colors, e.g. \"accent\" "
                              f"or \"darker(accent, 0.4)\", not a fixed color (got {v!r}): a fixed one "
                              f"wouldn't follow the color choosers")

    if "spin_gap" in data:
        v = data["spin_gap"]
        if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 12:
            errors.append(f"spin_gap must be a whole number of pixels from 0 to 12 (got {v!r})")
    if "dividers" in data and not _is_color_ref(data["dividers"], names):
        errors.append(f"dividers must be a palette color name, #RRGGBB or an expression (got {data['dividers']!r})")

    title_buttons = data.get("title_buttons", {})
    if not isinstance(title_buttons, dict):
        errors.append("'title_buttons' must be a table")
    else:
        for k, v in title_buttons.items():
            if k not in TITLE_BUTTON_KEYS:
                warnings.append(f"title_buttons.{k} is not a known title button setting and is ignored "
                                f"(known: {', '.join(TITLE_BUTTON_KEYS)})")
            elif k == "close_hover" and v in ("accent", "hover"):
                continue
            elif not _is_color_ref(v, names) or v in ("none", "transparent"):
                errors.append(f"title_buttons.{k} must be a palette color name, #RRGGBB or an expression "
                              + ("(or \"accent\" / \"hover\") " if k == "close_hover" else "")
                              + f"(got {v!r})")

    defaults = data.get("defaults", {})
    if not isinstance(defaults, dict):
        errors.append("'defaults' must be a table")
    else:
        for k, v in defaults.items():
            if k not in DEFAULT_KEYS:
                warnings.append(f"defaults.{k} is not a known setting and is ignored "
                                f"(known: {', '.join(DEFAULT_KEYS)})")
            elif k == "panel_label_weight":
                if v not in ("bold", "regular", "light"):
                    errors.append("defaults.panel_label_weight must be \"bold\", \"regular\" or \"light\"")
            else:
                lo, hi = DEFAULT_KEYS[k]
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
                    errors.append(f"defaults.{k} must be a number from {lo} to {hi}")

    edges = data.get("edges", {})
    if not isinstance(edges, dict):
        errors.append("'edges' must be a table")
        edges = {}
    for ename, edge in edges.items():
        if not isinstance(edge, dict):
            errors.append(f"edges.{ename} must be a table")
            continue
        for k, v in edge.items():
            where = f"edges.{ename}.{k}"
            if k not in EDGE_KEYS:
                warnings.append(f"{where} is not a known edge part and is ignored")
            elif k == "border":
                if not _is_color_ref(v, names):
                    errors.append(f"{where} must be a palette color name, 'none', #RRGGBB, or an expression "
                                  f"like \"darker(border_strong, 0.1)\" (got {v!r})")
            else:
                if not isinstance(v, dict):
                    errors.append(f"{where} must be a table like {{ y = 1, color = \"white\", alpha = 0.5 }}")
                    continue
                for lk, lv in v.items():
                    if k in ("sides", "left", "right") and lk == "y":
                        warnings.append(f"{where}.y has no effect on {k}; its width is x "
                                        f"(default 1px)")
                    if lk not in LAYER_KEYS:
                        warnings.append(f"{where}.{lk} is not a known layer setting and is ignored")
                    elif lk == "color":
                        if not _is_color_ref(lv, names):
                            errors.append(f"{where}.color must be a palette color name or #RRGGBB (got {lv!r})")
                    elif lk in ("grow", "inset", "adaptive"):
                        if not isinstance(lv, bool):
                            errors.append(f"{where}.{lk} must be true or false")
                    elif lk == "light":
                        if not _is_color_ref(lv, names):
                            errors.append(f"{where}.light must be a palette color name or #RRGGBB (got {lv!r})")
                        elif k != "recess":
                            warnings.append(f"{where}.light only matters on a recess layer")
                    elif lk in ("alpha", "alpha_dark", "light_alpha", "light_alpha_dark"):
                        if isinstance(lv, bool) or not isinstance(lv, (int, float)) or not 0 <= lv <= 1:
                            errors.append(f"{where}.{lk} must be a number from 0 to 1")
                    elif isinstance(lv, bool) or not isinstance(lv, (int, float)):
                        errors.append(f"{where}.{lk} must be a number")
                if "color" not in v:
                    errors.append(f"{where} needs a color")

    all_edges = set(BUILTIN_EDGES) | set(edges)
    if isinstance(panel, dict):
        for k in PANEL_EDGE_KEYS:
            if k in panel and panel[k] not in all_edges:
                errors.append(f"panel.{k} refers to an edge that doesn't exist: {panel[k]!r}")
    widgets = data.get("widgets", {})
    if not isinstance(widgets, dict):
        errors.append("'widgets' must be a table")
        widgets = {}
    for wname, w in widgets.items():
        where = f"widgets.{wname}"
        if wname not in WIDGETS:
            warnings.append(f"{where} is not a known widget and is ignored "
                            f"(known: {', '.join(WIDGETS)})")
            continue
        if not isinstance(w, dict):
            errors.append(f"{where} must be a table")
            continue
        for k, v in w.items():
            if k not in WIDGET_KEYS:
                warnings.append(f"{where}.{k} is not a known widget setting and is ignored")
            elif k == "like":
                if v not in WIDGETS:
                    errors.append(f"{where}.like must name another widget (got {v!r})")
            elif k.endswith("edge"):
                if v not in all_edges:
                    errors.append(f"{where}.{k} refers to an edge that doesn't exist: {v!r}")
            elif k in ("border", "hover_color", "color", "selected_color", "selected_border",
                       "hover_fg", "selected_fg", "pressed_color"):
                if k in WIDGET_ONLY_KEYS and wname not in WIDGET_ONLY_KEYS[k]:
                    warnings.append(f"{where}.{k} is only used by "
                                    f"{', '.join(WIDGET_ONLY_KEYS[k])} so far and is ignored")
                if not _is_color_ref(v, names):
                    errors.append(f"{where}.{k} must be a palette color name or #RRGGBB (got {v!r})")
            elif k in ("padding", "spacing"):
                if wname not in WIDGET_ONLY_KEYS[k]:
                    warnings.append(f"{where}.{k} is only used by panel_button so far and is ignored")
                lo, hi = PADDING_RANGE if k == "padding" else SPACING_RANGE
                if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
                    errors.append(f"{where}.{k} must be a whole number of pixels from {lo} to {hi} (got {v!r})")
            elif k == "tab_kind" and v not in TAB_KINDS:
                errors.append(f"{where}.tab_kind must be one of {', '.join(TAB_KINDS)}")
            elif k == "active_marker" and v not in ACTIVE_MARKERS:
                errors.append(f"{where}.active_marker must be one of {', '.join(ACTIVE_MARKERS)}")
            elif k == "hover_border":
                warnings.append(f"{where}.hover_border is no longer used (tabs follow "
                                f"toolbar_button) and can be removed")

    # 'like' cycles
    merged_like = {w: dict(BUILTIN_WIDGETS.get(w, {})) for w in WIDGETS}
    for wname, w in widgets.items():
        if wname in merged_like and isinstance(w, dict):
            merged_like[wname].update(w)
    for start in WIDGETS:
        seen, cur = [], start
        while "like" in merged_like.get(cur, {}):
            if cur in seen:
                errors.append(f"widgets.{start}: 'like' goes round in a circle ({' → '.join(seen + [cur])})")
                break
            seen.append(cur)
            cur = merged_like[cur]["like"]
    return errors, warnings


def load(path: Path) -> Style:
    """Load a style folder (containing style.toml) or a style.toml file."""
    path = Path(path)
    toml_path = path / "style.toml" if path.is_dir() else path
    try:
        data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise StyleError([f"{toml_path} not found"]) from exc
    except tomllib.TOMLDecodeError as exc:
        raise StyleError([f"{toml_path}: {exc}"]) from exc
    errors, warnings = check(data)
    if errors:
        raise StyleError(errors)
    extra = toml_path.parent / "extra.css"
    return Style(
        name=data["name"].strip(),
        path=toml_path,
        author=data.get("author", ""),
        description=data.get("description", ""),
        defaults={k: (v if isinstance(v, str) else int(v))
                  for k, v in data.get("defaults", {}).items() if k in DEFAULT_KEYS},
        adapt_strength=float(data.get("adapt_strength", DEFAULT_ADAPT_STRENGTH)),
        gradient_shape=data.get("gradient_shape", "smooth"),
        split_step=float(data.get("split_step", 0.4)),
        glass_return=float(data.get("glass_return", 0.4)),
        **{k: float(data.get(k, v)) for k, v in pal.INVERTED_DEFAULTS.items()},
        edges=copy.deepcopy(data.get("edges", {})),
        widgets=copy.deepcopy(data.get("widgets", {})),
        panel=copy.deepcopy(data.get("panel", {})),
        notification=copy.deepcopy(data.get("notification", {})),
        title_bar=copy.deepcopy(data.get("title_bar", {})),
        palette={k: v for k, v in (data.get("palette") or {}).items() if k in PALETTE_KEYS},
        title_buttons=copy.deepcopy(data.get("title_buttons", {})),
        focus_ring={k: v for k, v in (data.get("focus_ring") or {}).items() if k in FOCUS_RING_KEYS},
        dividers=data.get("dividers", "") or "",
        spin_gap=int(data.get("spin_gap", 0)),
        extra_css=extra.read_text(encoding="utf-8") if extra.exists() else "",
        warnings=warnings,
    )


def find(name: str, search_dirs: list[Path]) -> Style:
    """Find a style by the name inside its style.toml (your styles first, then
    the built-in ones). A folder's name is only a fallback, for a style.toml
    without a usable name: a copy left in a folder called "xl-Cheeselooks" but
    renamed inside to "xl-Cheeselooks-mine" must not stand in for xl-Cheeselooks."""
    fallback: Path | None = None
    broken: list[str] = []          # style files that can't be read: say so, not just "not found"
    for base in search_dirs:
        if not base.is_dir():
            continue
        for sub in sorted(base.iterdir()):
            toml_path = sub / "style.toml"
            if not toml_path.exists():
                continue
            try:
                data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
            except tomllib.TOMLDecodeError as exc:
                data = {}
                broken.append(f"{toml_path}: {exc}")
            if data.get("name") == name:
                return load(sub)
            if fallback is None and sub.name == name and not isinstance(data.get("name"), str):
                fallback = sub
    if fallback is not None:
        return load(fallback)
    problems = [f"style '{name}' not found in: {', '.join(str(d) for d in search_dirs)}"]
    if broken:
        problems += [f"this style file can't be read (a typo?), so its name is unknown: {b}" for b in broken]
    raise StyleError(problems)


# --------------------------------------------------------------------------
# Turning edges into CSS
# --------------------------------------------------------------------------

def _resolve_color(ref: str, palette: dict[str, str]) -> str:
    if ref in palette:
        return palette[ref]
    if pal.is_hex(ref):
        return pal.normalize(ref)
    if "(" in ref:
        from . import render
        return pal.normalize(render.evaluate(ref, palette))
    raise KeyError(ref)


def _lightness(color: str) -> float:
    """Perceived lightness, 0 (black) to 100 (white): CIE L*."""
    y = pal.luminance(color)
    return 116 * y ** (1 / 3) - 16 if y > 0.008856 else 903.3 * y


def _adapt(layer_color: str, surface: str | None, reference: str | None,
           strength: float = DEFAULT_ADAPT_STRENGTH) -> float:
    """How much to scale a surface layer so it looks as strong on `surface`
    as the style author saw it on `reference` (the normal button). A white
    line on coral is a far bigger jump than on a near-white button, so it is
    toned down there. Only ever reduces. strength (the style's
    adapt_strength) softens it: 1 = fully equal, 0 = no adapting."""
    if not surface or not reference:
        return 1.0
    want = abs(_lightness(layer_color) - _lightness(reference))
    have = abs(_lightness(layer_color) - _lightness(surface))
    if have <= want or have < 1:
        return 1.0
    return max(0.15, (want / have) ** strength)


# GTK 4 draws a box-shadow blur about half as wide as GTK 3 does for the same
# value (measured with its cairo renderer: a 3px fade in GTK 3 is a crisp
# 1-2px band in GTK 4), so the GTK 4 shadows are written with the blur doubled.
GTK4_BLUR_SCALE = 2.0
# GTK 4.14's default GPU renderer (ngl) draws a partly transparent inset shadow
# as if its colour were already premultiplied, so light ones (white
# highlights) come out solid white whatever their alpha; black is unaffected.
# GTK 4 inset layers are therefore written as solid colours: the surface with
# the layer blended in, which is what the transparent colour would give.


def _layer_css(kind: str, layer: dict[str, Any], palette: dict[str, str], depth: float, dark: bool,
               surface: str | None = None, strength: float = DEFAULT_ADAPT_STRENGTH,
               blur_scale: float = 1.0, solid_inset: bool = False) -> str | None:
    scale = depth / 50.0
    alpha = layer.get("alpha_dark", layer.get("alpha", 1.0)) if dark else layer.get("alpha", 1.0)
    base_color = _resolve_color(layer["color"], palette)
    if kind in SURFACE_LAYERS and layer.get("adaptive", True):
        alpha *= _adapt(base_color, surface, palette.get("button"), strength)
    alpha = min(1.0, alpha * scale)
    if alpha <= 0.001:
        return None
    color = pal.rgba(base_color, alpha)
    is_inset = kind in ("highlight", "shade", "inner", "sides", "left", "right") or (
        kind in ("ring", "outline") and layer.get("inset", kind == "ring"))
    if solid_inset and is_inset and alpha < 0.999:
        # the colour this layer gives on the widget's own face, as a solid colour
        color = pal.mix(surface or palette.get("button", base_color), base_color, alpha)
    grow = scale if layer.get("grow") else 1.0

    def px(v: float) -> str:
        v = round(v, 1)
        return "0" if v == 0 else f"{v:g}px"

    if kind in ("sides", "left", "right"):
        # a line inside the left and/or right edge: x = width in px (default 1),
        # blur = fade inward over that many px (0 = crisp line)
        w = abs(layer.get("x", 1))
        blur = layer.get("blur", 0) * blur_scale
        if blur:
            # Keep the fade on its own edge: a blurred inset shadow would also
            # glow along the top and bottom. Shrink it by the blur (negative
            # spread) and push it out by the same amount.
            tail = f" {px(blur)} {px(-blur)}"
            w += blur
        else:
            tail = " 0"
        left = f"inset {px(w)} 0{tail} {color}"
        right = f"inset -{px(w)} 0{tail} {color}"
        return {"sides": f"{left}, {right}", "left": left, "right": right}[kind]
    if kind == "recess":
        # the background around the button pressed in a little: a 1px ring just
        # outside the border, darker along the top and left (color), lighter
        # along the bottom and right (light). Two outer shadows, the dark one
        # shifted up-left and the light one down-right, so they never overlap
        # (light over dark came out darker than a near-white background).
        width = layer.get("width", 1)
        la = (layer.get("light_alpha_dark", layer.get("light_alpha", alpha / scale)) if dark
              else layer.get("light_alpha", alpha / scale))
        la = min(1.0, la * scale)
        light = pal.rgba(_resolve_color(layer.get("light", "white"), palette), la)
        return f"{px(width)} {px(width)} 0 {light}, -{px(width)} -{px(width)} 0 {color}"
    if kind in ("ring", "outline"):
        width = layer.get("width", 1)
        inset = layer.get("inset", kind == "ring")
        return f"{'inset ' if inset else ''}0 0 0 {px(width)} {color}"
    x = layer.get("x", 0)
    y = layer.get("y", 0) * grow
    blur = layer.get("blur", 0) * grow * blur_scale
    spread = layer.get("spread", 0)
    inset = kind in ("highlight", "shade", "inner")
    if kind in ("highlight", "shade") and blur and "spread" not in layer and y:
        # Same trick as for the side layers: keep a top or bottom fade off the
        # left and right edges.
        spread = -blur
        y += blur if y > 0 else -blur
    parts = [px(x), px(y), px(blur)]
    if spread:
        parts.append(px(spread))
    return f"{'inset ' if inset else ''}{' '.join(parts)} {color}"


def edge_css(edge: dict[str, Any], palette: dict[str, str], depth: float,
             border_override: str | None = None, surface: str | None = None,
             strength: float = DEFAULT_ADAPT_STRENGTH) -> dict[str, str]:
    """Return {'border', 'shadow' (GTK, all layers), 'st_shadow' (Cinnamon, one layer)}."""
    dark = pal.is_dark(palette)
    border_ref = border_override or edge.get("border", "none")
    if border_ref in ("none", "transparent"):
        border = "transparent"
    else:
        border = _resolve_color(border_ref, palette)
    layers = {k: _layer_css(k, edge[k], palette, depth, dark, surface, strength) for k in LAYER_KINDS if k in edge}
    gtk = [layers[k] for k in LAYER_KINDS if layers.get(k)]
    inset = [layers[k] for k in LAYER_KINDS if layers.get(k) and layers[k].startswith("inset")]
    layers4 = {k: _layer_css(k, edge[k], palette, depth, dark, surface, strength, GTK4_BLUR_SCALE,
                             solid_inset=True)
               for k in LAYER_KINDS if k in edge}
    gtk4 = [layers4[k] for k in LAYER_KINDS if layers4.get(k)]
    inset4 = [layers4[k] for k in LAYER_KINDS if layers4.get(k) and layers4[k].startswith("inset")]
    st = next((layers[k] for k in ST_PRIORITY if layers.get(k)), None)
    return {
        "border": border,
        "shadow": ", ".join(gtk) if gtk else "none",
        "inset_shadow": ", ".join(inset) if inset else "none",
        "g4_shadow": ", ".join(gtk4) if gtk4 else "none",
        "g4_inset_shadow": ", ".join(inset4) if inset4 else "none",
        "st_shadow": st or "none",
        # the layers outside the widget (recess ring, drop shadow, outer
        # outline), for a joined group's box: its buttons can't each have them,
        # they'd overlap the next button
        "outer": ", ".join(layers[k] for k in ("recess", "shadow", "outline")
                           if layers.get(k) and not layers[k].startswith("inset")) or "none",
        "g4_outer": ", ".join(layers4[k] for k in ("recess", "shadow", "outline")
                              if layers4.get(k) and not layers4[k].startswith("inset")) or "none",
    }


def ring_css(css: dict[str, str]) -> tuple[str, str, str]:
    """An edge drawn inside a widget that has no border of its own (menu items,
    sidebar rows, the main menu's items): its border as a 1px inset line plus its
    inner layers, so nothing moves. (GTK 3, GTK 4, Cinnamon: one layer, the line)"""
    line = f"inset 0 0 0 1px {css['border']}" if css["border"] != "transparent" else None

    def join(inner: str) -> str:
        parts = [x for x in (line, inner if inner != "none" else None) if x]
        return ", ".join(parts) or "none"
    st = line or (css["st_shadow"] if css["st_shadow"].startswith("inset") else "none")
    return join(css["inset_shadow"]), join(css["g4_inset_shadow"]), st


def _lines(border: str) -> str:
    """Only the top and bottom of a ring: for tree-view rows (Nemo's sidebar),
    whose cells each draw the row's shadow, so sides would show between them."""
    if border == "transparent":
        return "none"
    return f"inset 0 1px {border}, inset 0 -1px {border}"


def resolved_widgets(style: Style) -> dict[str, dict[str, Any]]:
    """Each widget's settings with 'like' and built-in fallbacks applied."""
    raw = {w: {**BUILTIN_WIDGETS.get(w, {}), **style.widgets.get(w, {})} for w in WIDGETS}
    out: dict[str, dict[str, Any]] = {}

    def resolve(name: str) -> dict[str, Any]:
        if name in out:
            return out[name]
        spec = dict(raw[name])
        base_name = spec.pop("like", None)
        result = dict(resolve(base_name)) if base_name else {}
        for face, fg in FACE_FG.items():
            if face in spec and fg not in spec:
                result.pop(fg, None)
        result.update(spec)
        out[name] = result
        return result

    for w in WIDGETS:
        resolve(w)
    return out


def widget_tokens(style: Style, palette: dict[str, str], depth: float) -> dict[str, str]:
    """Tokens like w.button.shadow, w.button.hover_st_shadow, w.tab.active_marker."""
    edges = {**copy.deepcopy(BUILTIN_EDGES), **style.edges}
    tokens: dict[str, str] = {}
    for wname, spec in resolved_widgets(style).items():
        border_override = spec.get("border")
        face = (_resolve_color(spec["color"], palette) if spec.get("color")
                else palette.get(WIDGET_FACE.get(wname, "button")))
        hover_face = _resolve_color(spec["hover_color"], palette) if spec.get("hover_color") else face
        surfaces = {"rest": face, "hover": hover_face, "pressed": palette.get("pressed"), "focus": face}
        for state in STATES:
            key = "edge" if state == "rest" else f"{state}_edge"
            ename = spec.get(key, spec.get("edge", "flat"))
            css = edge_css(edges[ename], palette, depth,
                           border_override if ename != "flat" else None, surfaces[state],
                           style.adapt_strength)
            prefix = f"w.{wname}." + ("" if state == "rest" else f"{state}_")
            tokens[prefix + "border"] = css["border"]
            tokens[prefix + "shadow"] = css["shadow"]
            tokens[prefix + "inset_shadow"] = css["inset_shadow"]
            tokens[prefix + "g4_shadow"] = css["g4_shadow"]               # GTK 4: blur doubled
            tokens[prefix + "g4_inset_shadow"] = css["g4_inset_shadow"]
            # the inner shadows plus a 1px line just outside the right edge, for
            # joined buttons that must draw the edge they share with the next one
            seam = f"1px 0 0 0 {css['border']}"
            tokens[prefix + "seam_shadow"] = (seam if css["inset_shadow"] == "none"
                                              else f"{seam}, {css['inset_shadow']}")
            tokens[prefix + "st_shadow"] = css["st_shadow"]
            ring = ring_css(css)
            tokens[prefix + "ring"], tokens[prefix + "g4_ring"], tokens[prefix + "st_ring"] = ring
            tokens[prefix + "lines"] = _lines(css["border"])
            tokens[prefix + "outer"] = css["outer"]
            tokens[prefix + "g4_outer"] = css["g4_outer"]
        hover_color = spec.get("hover_color")
        if hover_color:
            tokens[f"w.{wname}.hover_color"] = _resolve_color(hover_color, palette)
        for k in ("color", "selected_color", "selected_border", "hover_fg", "selected_fg",
                  "pressed_color"):
            if spec.get(k):
                tokens[f"w.{wname}.{k}"] = _resolve_color(spec[k], palette)
        if wname == "scrollbar":
            # flat edges ignore a border, so the scrollbar's is its outline
            tokens["w.scrollbar.outline"] = (_resolve_color(spec["border"], palette)
                                             if spec.get("border") not in (None, "none", "transparent")
                                             else "transparent")
        sel = spec.get("selected_border") if wname == "sidebar_row" else None
        sel = _resolve_color(sel, palette) if sel not in (None, "none", "transparent") else None
        tokens[f"w.{wname}.selected_ring"] = f"inset 0 0 0 1px {sel}" if sel else "none"
        tokens[f"w.{wname}.selected_lines"] = _lines(sel or "transparent")
        for k in ("padding", "spacing"):
            if k in spec:
                tokens[f"w.{wname}.{k}"] = str(spec[k])
        for k in ("tab_kind", "active_marker"):
            if k in spec:
                tokens[f"w.{wname}.{k}"] = spec[k]
    return tokens
