"""Build the complete token table that templates are filled from.

Token names are lowercase with dots for areas, for example:

    accent, accent_rgb, select, button_top, button_bottom, r, r2, ctl
    w.button.shadow, w.entry.focus_border          (style edges, Global palette)
    panel.pb_rest_top, panel.r, panel.w.panel_button.st_shadow
    menu.menu_hover, menu.r2, menu.w.menu_item.hover_color
    wb.title_top, wb.height, wb.button_layout
    term.bg, tooltip.bg, scrollbar.r, focus.ring

Every color token also has a <name>_rgb twin ("250, 133, 98") for rgba().
"""

from __future__ import annotations

import colorsys
import dataclasses
import re

from . import desktop
from . import palette as pal
from . import render, shape
from . import styles as sty
from . import gtk4, matepanel, metacity, titlebuttons, panelmarker, spin, tabs, xfwm

DESKTOP = desktop.current()      # the desktop the theme is for (MATE: menus follow Global)

THEME_NAME = "Theme-Roller"   # the theme as Mint's Themes settings lists it, and its folder (xl_cheese,
                              # 24 Nov: it says which tool to open to change it)
OLD_THEME_NAMES = ("xl-Cheeselooks",)   # 0.9.0 and before: still ours, moved to the new name at Apply
SCROLL_SLIDER_BORDER = 4   # px, Mint-Y's transparent border around the scrollbar thumb
HOVER_CALIBRATION = 0.8

GRADIENT_COLORS = (
    "button", "button_hover", "accent", "accent_hover", "select", "sidebar_select", "hover",
    "sidebar_hover", "menu_hover", "fav_hover", "menubar_hover", "panel",
    "pb_rest", "pb_hover", "pb_focus", "pb_attention", "destructive", "pressed",
)


# libadwaita's named accents (GNOME 47+)
ADW_ACCENTS = {
    "blue": "#3584E4", "teal": "#2190A4", "green": "#3A944A", "yellow": "#C88800",
    "orange": "#ED5B00", "red": "#E62D42", "pink": "#D56199", "purple": "#9141AC",
    "slate": "#6F8396",
}

LAYOUTS = {"right": ":minimize,maximize,close", "left": "close,minimize,maximize:"}


def nearest_adw_accent(color: str) -> str:
    r, g, b = (v / 255 for v in pal.to_rgb(color))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.18 or l < 0.12 or l > 0.92:
        return "slate"
    best, best_d = "blue", 9.0
    for name, ref in ADW_ACCENTS.items():
        if name == "slate":
            continue
        rr, gg, bb = (v / 255 for v in pal.to_rgb(ref))
        h2, _, _ = colorsys.rgb_to_hls(rr, gg, bb)
        d = min(abs(h - h2), 1 - abs(h - h2))
        if d < best_d:
            best, best_d = name, d
    return best


def _add_colors(tokens: dict[str, str], prefix: str, colors: dict[str, str]) -> None:
    for name, value in colors.items():
        tokens[prefix + name] = value
        tokens[prefix + name + "_rgb"] = pal.rgb_triplet(value)


def _add_gradients(tokens: dict[str, str], prefix: str, palette: dict[str, str], amount: float) -> None:
    for name in GRADIENT_COLORS:
        top, bottom = pal.gradient(palette[name], amount)
        _add_colors(tokens, prefix, {name + "_top": top, name + "_bottom": bottom})


def _entry_hover(t: dict[str, str], style: sty.Style, theme: dict[str, str], hover: float) -> None:
    """Text fields hovered (xl_cheese, 24 Nov: they had no hover; buttons do): the
    style's entry hover_edge if it gives one (e.g. an accent border, as KDE's
    Breeze), else the resting border a step toward the text, as a button's hover
    border is. Focus (the accent) still wins."""
    if "hover_edge" in (style.widgets.get("entry") or {}):
        return
    rest = t["w.entry.border"]
    t["w.entry.hover_border"] = (pal.mix(rest, theme["text"], min(1.0, 0.22 * hover)) if rest.startswith("#")
                                 else theme["border_hover"])


def _add_widgets(tokens: dict[str, str], prefix: str, style: sty.Style,
                 palette: dict[str, str], depth: float, amount: float) -> None:
    wt = sty.widget_tokens(style, palette, depth)
    # faces get a gradient pair and a readable text color:
    # w.X.color -> w.X.color_top/_bottom/_fg, w.X.hover_color -> w.X.hover_top/..., etc.
    faces = {".color": "color_", ".hover_color": "hover_", ".selected_color": "selected_",
             ".pressed_color": "pressed_"}
    for k, v in list(wt.items()):
        for suffix, out in faces.items():
            if k.endswith(suffix):
                base = k[: -len(suffix) + 1]
                top, bottom = pal.gradient(v, amount)
                wt[base + out + "top"], wt[base + out + "bottom"] = top, bottom
                if base + out + "fg" in wt:    # the style chose this text color
                    continue
                # on the accent itself, the theme's text-on-accent; otherwise
                # whichever of text / text-on-accent reads better on this face
                wt[base + out + "fg"] = (palette["accent_fg"] if v == palette["accent"] else
                                         pal.text_on(v, palette["text"], palette["accent_fg"]))
    for k, v in wt.items():
        tokens[prefix + k] = v


def _add_face_gradients(t: dict[str, str], style: sty.Style) -> None:
    """X_grad for every X_top / X_bottom pair: the whole CSS gradient, smooth or
    split (glossy) as the style says. GTK templates use these for faces; the
    title bar and Cinnamon (two-colour gradients only) use the plain pair."""
    for key in [k for k in t if k.endswith("_top")]:
        base = key[: -len("_top")]
        # colours only: wb.button_pad_top / _bottom are spacings (xl-Gummy with the
        # Gargantuan buttons crashed the preview: "not a hex color: '1'", xl_cheese)
        if (base + "_bottom" in t and not key.endswith("_rgb")
                and str(t[key]).startswith("#") and str(t[base + "_bottom"]).startswith("#")):
            if style.gradient_shape == "inverted" and base.startswith("w.tab."):
                # a tab sits on its page: no dark bottom edge (xl_cheese), as the title bar
                t[base + "_grad"] = pal.stops_css(pal.inverted_run(t[key], t[base + "_bottom"],
                                                                   style.inverted_edge, style.inverted_glow))
                continue
            t[base + "_grad"] = pal.gradient_css(t[key], t[base + "_bottom"],
                                                 style.gradient_shape, style.split_step,
                                                 style.glass_return, style.inverted_edge,
                                                 style.inverted_glow, style.inverted_shade)


def _sidebar_colors(style: sty.Style, theme: dict[str, str]) -> tuple[dict[str, str], tuple[str, str]]:
    """sidebar_row's hover_color / selected_color in place of the theme's
    sidebar_hover / sidebar_select, and the text on each (hover_fg / selected_fg,
    else whichever of text / text-on-accent reads better on a face the style chose)."""
    spec = style.widgets.get("sidebar_row") or {}
    theme = dict(theme)
    fgs = []
    for face_key, fg_key, token, default_fg in (("hover_color", "hover_fg", "sidebar_hover", theme["text"]),
                                                ("selected_color", "selected_fg", "sidebar_select",
                                                 theme["accent_fg"])):
        if spec.get(face_key):
            theme[token] = sty._resolve_color(spec[face_key], theme)
        if spec.get(fg_key):
            fgs.append(sty._resolve_color(spec[fg_key], theme))
        elif spec.get(face_key) and theme[token] != theme["accent"]:
            fgs.append(pal.text_on(theme[token], theme["text"], theme["accent_fg"]))
        else:
            fgs.append(default_fg)
    return theme, (fgs[0], fgs[1])


def _derive(style: sty.Style, accent: str, bg: str, text: str, hover: float) -> dict[str, str]:
    """The palette, with the style's button color (widgets.button.color) as the
    button face when it sets one. The expression is read against the plain
    palette (so "darker(button, 0.05)" starts from the usual button), then the
    palette is worked out again from that face, so the default button hover
    and gradients follow it."""
    plain = pal.derive(accent, bg, text, hover)
    face = style.widgets.get("button", {}).get("color")
    # [palette]: surfaces read against the plain palette too
    surfaces = {k: sty._resolve_color(v, plain) for k, v in style.palette.items()}
    if not face and not surfaces:
        return plain
    return pal.derive(accent, bg, text, hover, button_face=sty._resolve_color(face, plain) if face else None,
                      surfaces=surfaces)


def _without_button_color(style: sty.Style) -> sty.Style:
    """The style for widget tokens once the button color is in the palette: the
    key is dropped, so widgets that copy button (combo, linked...) don't apply
    the expression a second time."""
    button = style.widgets.get("button")
    if not button or "color" not in button:
        return style
    widgets = {**style.widgets, "button": {k: v for k, v in button.items() if k != "color"}}
    return dataclasses.replace(style, widgets=widgets)


def build(settings: dict, style: sty.Style, panel_height: int = shape.DEFAULT_PANEL_HEIGHT,
          overlay_scrollbars: bool | None = None) -> dict[str, str]:
    """overlay_scrollbars: Mint's own switch, used when Details doesn't choose a mode."""
    g = settings["global"]
    depth = settings["style"]["depth"]
    # unfocused windows draw button layers at this fraction of their strength
    unfocused_depth = settings["style"].get("unfocused_depth", 70) / 100
    amount = g["gradient"] / 100
    # Calibrated so the slider's center (50) is xl_cheese's chosen look, which was
    # 40 on the original scale: h = value / 50 x 0.8.
    hover = g["hover_strength"] / 50 * HOVER_CALIBRATION
    render.LIFT_SCALE = g["hover_strength"] / 50     # style lift() hovers follow the slider too
    theme = _derive(style, g["accent"], g["bg"], g["text"], hover)
    theme, sidebar_fg = _sidebar_colors(style, theme)
    # the button color is in the palette now; widget tokens use the style without it
    face_style, style = style, _without_button_color(style)
    t: dict[str, str] = {}

    # --- meta
    t["theme_name"] = THEME_NAME
    t["theme_comment"] = f"A Linux Mint theme you style yourself (style: {style.name})"
    t["style_name"] = style.name
    # the icon theme picking the whole theme sets (MATE's Appearance does):
    # ours when the Icons tab makes one (same name as the theme), else Mint-Y
    t["icon_theme"] = THEME_NAME if settings.get("icons", {}).get("enabled") else "Mint-Y"
    t["is_dark"] = "true" if pal.is_dark(theme) else "false"
    t["gtk2_base"] = "Mint-Y-Dark" if pal.is_dark(theme) else "Mint-Y"   # gtk-2.0/gtkrc borrows it

    # --- Global palette, gradients, shape, timing, style edges
    _add_colors(t, "", theme)
    t["sidebar_hover_fg"], t["sidebar_select_fg"] = sidebar_fg
    # hovered list rows (activatable rows on a list): a text tint that follows
    # Hover strength (Mint-Y's is a fixed 3%)
    t["row_hover"] = pal.rgba(theme["text"], 0.075 * hover)
    # the frame round a notebook's pages (Mint-Y's), which the tabs join
    # dividers, the lines between sections (frames, panes, toolbars, lists,
    # statusbars, tab frames, sidebars, separators): the style's `dividers`,
    # else mixed toward the text (Mint-Y's way: lighter than the background on
    # dark themes; Mint-Y Dark's own are darker)
    t["dividers"] = (sty._resolve_color(style.dividers, theme) if style.dividers
                     else pal.mix(theme["bg"], theme["text"], 0.234))
    t["frame"] = t["dividers"]
    t["separator_divider"] = t["dividers"] if style.dividers else pal.rgba(theme["text"], 0.1)
    _add_gradients(t, "", theme, amount)
    for k, v in shape.shape_tokens(g["size"], g["roundness"]).items():
        t[k] = str(v)
    t["hover_in_ms"] = str(g["hover_in_ms"])
    t["hover_out_ms"] = str(g["hover_out_ms"])
    _add_widgets(t, "", style, theme, depth, amount)
    _entry_hover(t, style, theme, hover)
    # joined buttons whose container draws no CSS (Nemo's path bar): each
    # button carries its share of the group's outer layers (recess, shadow)
    for state in ("", "hover_", "pressed_"):
        inset = t[f"w.linked.{state}inset_shadow"]
        both = ", ".join(x for x in (inset, t["w.linked.outer"]) if x and x != "none") or "none"
        for pos in ("first", "middle", "last", "only"):
            # Nemo paints its folder buttons right to left (then its ◀ and ▶
            # scroll buttons, ▶ last of all: it takes the left-to-right end)
            t[f"w.linked.{state}{pos}_shadow"] = titlebuttons._group_shadow(both, pos, rtl_paint=True)
        t[f"w.linked.{state}ltr_last_shadow"] = titlebuttons._group_shadow(both, "last")
        # outer layers only, for Nemo's shared-edge rules (they add their own)
        t[f"w.linked.rtl_outer_{state}middle"] = titlebuttons._group_shadow(t["w.linked.outer"], "middle",
                                                                            rtl_paint=True)
        if state:
            # Nemo's shared edge (its seam) plus the group's piece, as one list
            # (a seam or a piece can be "none", e.g. at Depth 0)
            parts = [t[f"w.linked.{state}seam_shadow"], t[f"w.linked.rtl_outer_{state}middle"]]
            t[f"w.linked.nemo_{state}seam_shadow"] = ", ".join(x for x in parts if x and x != "none") or "none"
        # every other joined group: GTK boxes paint left to right
        _linked_ltr(t, "w.", state)
    t["style.extra_css"] = style.extra_css
    _add_face_gradients(t, style)
    t["tabs.css"] = tabs.css(t)
    t["tabs4.css"] = tabs.css(t, gtk4=True)
    t["tabs_adw.css"] = tabs.adw_css(t)
    t["spin.css"] = spin.css(t, style.spin_gap)
    t["spin4.css"] = spin.css(t, style.spin_gap, gtk4=True)
    t.update(gtk4.tokens(t))

    # --- Panel & Menu: shared colors, separate shapes
    p = settings["panel"]
    if p["separate_colors"]:
        pcolors = _derive(face_style, p["accent"] or g["accent"], p["bg"] or g["bg"], p["text"] or g["text"], hover)
    else:
        pcolors = theme
    ps, ms = p["panel_shape"], p["menu_shape"]
    p_round, p_grad = (g["roundness"], g["gradient"]) if ps["follow_global"] else (ps["roundness"], ps["gradient"])
    # menus: Menu roundness for the menu itself, Menu-item roundness for its
    # items (the main menu's; panel and tray menus' once Menu style is your
    # own, below), Global's gradient
    # on MATE, Menu style isn't shown and menus follow Global (app.MATE_SKIPPED)
    follow = ms["follow_global"] or DESKTOP == desktop.MATE
    m_round = g["roundness"] if follow else ms["roundness"]
    m_item_round = g["roundness"] if follow else ms.get("item_roundness", ms["roundness"])
    m_grad = g["gradient"]
    ctl = shape.size_value(g["size"])

    if style.panel.get("color"):
        # the style's panel color; its gradient and opacity are added as usual
        pcolors = {**pcolors, "panel": sty._resolve_color(style.panel["color"], pcolors)}
    _add_colors(t, "panel.", pcolors)
    _add_gradients(t, "panel.", pcolors, p_grad / 100)
    _add_widgets(t, "panel.", style, pcolors, depth, p_grad / 100)
    t["panel.r"] = str(shape.radius(p_round, panel_height))
    t["panel.height"] = str(panel_height)
    # light: 300, which needs a font with a Light face (Ubuntu, Noto Sans,
    # Inter...); a font without one shows Regular
    t["panel.label_weight"] = {"bold": "bold", "regular": "normal", "light": "300"}[p["label_weight"]]
    # the focused window's label: one step heavier, so it still stands out
    t["panel.label_weight_focus"] = {"bold": "bold", "regular": "bold", "light": "normal"}[p["label_weight"]]
    t["panel.opacity"] = f"{p['panel_opacity'] / 100:g}"
    # MATE's panel (GTK): before Cinnamon's inverted panel turns the colours over
    t["mate_panel.css"] = matepanel.css(t, style)
    t["xfce_panel.css"] = matepanel.xfce_css(t, style)
    t["panel_shape.css"] = _panel_shape_css(t, style.panel)
    t["panel_buttons_shape.css"] = _invert_panel_buttons(t, style.panel)
    t["panel_marker.css"] = panelmarker.css(t)

    # Cinnamon menus use the shell menu colors under the same names, so a
    # style's "menu_hover" means the right thing in GTK and in Cinnamon.
    mcolors = dict(pcolors, menu_bg=pcolors["shell_menu_bg"], menu_hover=pcolors["shell_menu_hover"])
    if style.panel.get("menu_bg"):
        # [panel] menu_bg: the Cinnamon menus' background; what's worked out
        # from it (hover, favorites column) keeps its step from it
        old, new = mcolors["menu_bg"], sty._resolve_color(style.panel["menu_bg"], mcolors)
        for k in ("menu_hover", "fav_bg", "fav_hover"):
            mcolors[k] = _shift(mcolors[k], old, new)
        mcolors["menu_bg"] = mcolors["shell_menu_bg"] = new
    _add_colors(t, "menu.", mcolors)
    _add_gradients(t, "menu.", mcolors, m_grad / 100)
    _add_widgets(t, "menu.", style, mcolors, depth, m_grad / 100)
    # the main menu's selected category: [panel] menu_category (older styles:
    # menu_item's selected_color), else Mint-Y's grey
    mi = sty.resolved_widgets(style).get("menu_item", {})
    cat_expr = style.panel.get("menu_category") or mi.get("selected_color") or "mix(menu_bg, text, 0.123)"
    cat = sty._resolve_color(cat_expr, mcolors)
    t["menu.category"] = cat
    t["menu.category_top"], t["menu.category_bottom"] = pal.gradient(cat, m_grad / 100)
    t["menu.category_fg"] = (mcolors["accent_fg"] if cat == mcolors["accent"] else
                             pal.text_on(cat, mcolors["text"], mcolors["accent_fg"]))
    # the main menu's hover: [panel] menu_hover / menu_hover_fg, else a step
    # toward the text (the favorites column steps from its own background)
    if style.panel.get("menu_hover"):
        mh = sty._resolve_color(style.panel["menu_hover"], mcolors)
        # on the darker favorites column, the same step from its background
        fav_h = _shift(mh, mcolors["menu_bg"], mcolors["fav_bg"])
    else:
        mh, fav_h = mcolors["menu_hover"], mcolors["fav_hover"]
    if style.panel.get("menu_fav_hover"):
        fav_h = sty._resolve_color(style.panel["menu_fav_hover"], mcolors)
    if style.panel.get("menu_hover_fg"):
        mh_fg = sty._resolve_color(style.panel["menu_hover_fg"], mcolors)
    elif style.panel.get("menu_hover"):
        mh_fg = (mcolors["accent_fg"] if mh == mcolors["accent"] else
                 pal.text_on(mh, mcolors["text"], mcolors["accent_fg"]))
    else:
        mh_fg = mcolors["text"]
    # a see-through menu shows the desktop through it, washing out a hover that
    # is a small step from the menu's colour: below 99% Menu opacity the step
    # grows, to 2.8 times at the lowest (30%) (xl_cheese), but never so far
    # that the hover crowds its text (xl_cheese: at 30% it went dark under it)
    boost = menu_hover_boost(p["menu_opacity"])
    mh = _boost_hover(mh, mcolors["menu_bg"], mh_fg, boost)
    fav_h = _boost_hover(fav_h, mcolors["fav_bg"], mh_fg, boost)
    t["menu.main_hover"], t["menu.main_hover_fg"], t["menu.fav_main_hover"] = mh, mh_fg, fav_h
    t["menu.main_hover_top"], t["menu.main_hover_bottom"] = pal.gradient(mh, m_grad / 100)
    # Cinnamon 6.4's sidebar (favorites with names, places, system buttons) has
    # its own background (Mint-Y's), lighter than the menu on dark themes: its
    # hover is the menu's hover moved by as much, or menu_fav_hover
    side_bg = pal.mix(mcolors["menu_bg"], mcolors["text"], 0.123)
    side_h = (fav_h if style.panel.get("menu_fav_hover") else _shift(mh, mcolors["menu_bg"], side_bg))
    t["menu.sidebar_bg"], t["menu.side_hover"] = side_bg, side_h
    t["menu.side_hover_top"] = side_h
    t["menu.side_hover_bottom"] = pal.gradient(side_h, m_grad / 100)[1]
    t["menu.side_hover_fg"] = (mh_fg if not style.panel.get("menu_fav_hover") else
                               pal.text_on(side_h, mcolors["text"], mcolors["accent_fg"]))
    # the favorites' hover only shades downward: on their short square buttons a
    # lightened top washed out (xl-Classic Dark), so the top is the hover itself
    t["menu.fav_main_hover_top"] = fav_h
    t["menu.fav_main_hover_bottom"] = pal.gradient(fav_h, m_grad / 100)[1]
    # [panel] menu_hover_edge / menu_category_edge: a 1px line inside the item
    edges = {**sty.BUILTIN_EDGES, **style.edges}
    for key, name, surface in (("menu_hover_edge", "main_hover", mh), ("menu_category_edge", "category", cat)):
        ename = style.panel.get(key, "flat")
        css = sty.edge_css(edges[ename], mcolors, depth, None, surface, style.adapt_strength)
        t[f"menu.{name}_ring"] = sty.ring_css(css)[2]
    t["menu.fav_hover_ring"] = t["menu.side_hover_ring"] = t["menu.main_hover_ring"]
    t["menu_hover_shape.css"] = _invert_menu_hovers(t, style.panel, ctl)
    # [panel] menu_see_through: the main menu's hovers and selected category as
    # see-through as the menu (Menu opacity), so the desktop shows through them too
    # (each as the most see-through tint that looks the same on the menu)
    if style.panel.get("menu_see_through"):
        unders = {"main_hover": mcolors["menu_bg"], "category": mcolors["menu_bg"],
                  "fav_main_hover": mcolors["fav_bg"], "side_hover": side_bg}
        for base, under in unders.items():
            for k in (base, base + "_top", base + "_bottom"):
                if f"menu.{k}" in t:
                    t[f"menu.{k}"] = pal.overlay(t[f"menu.{k}"], under)
    m_r = shape.radius(m_round, ctl)
    t["menu.r"] = str(m_r)
    t["menu.r2"] = str(shape.window_radius(m_r))
    t["menu.item_r"] = str(shape.radius(m_item_round, ctl))         # the main menu's items
    # other menus' items (panel and tray menus; Cinnamon's applet and
    # right-click menus), by Menu-item roundness: square and edge to edge up
    # to 30, rounded and 6px in from the sides above (as lists), with room
    # at the ends so a hovered item's corners stay inside the menu's
    square = m_item_round <= SQUARE_LISTS_AT
    t["menu.pop_item_r"] = "0" if square else t["menu.item_r"]
    t["menu.pop_side"] = "0" if square else "6"
    t["menu.pop_end"] = str(shape.menu_end_padding(int(t["menu.r2"]), int(t["menu.pop_item_r"]),
                                                   int(t["menu.pop_side"])))
    t["menu.opacity"] = f"{p['menu_opacity'] / 100:g}"
    t["mate_panel.css"] += "\n" + matepanel.menu_css(t, style)
    t["xfce_panel.css"] += "\n" + matepanel.whisker_css(t)
    t["mate_panel.css"] += "\n" + matepanel.popup_menus_css(t, matepanel.MATE, style)
    t["xfce_panel.css"] += "\n" + matepanel.popup_menus_css(t, matepanel.XFCE, style)
    t["xapp_menus.css"] = matepanel.xapp_menus_css(t, style)
    # notification popups: the style's kind of accent, your opacity
    t["notification.opacity"] = f"{p['notification_opacity'] / 100:g}"
    n = style.notification
    n_color = sty._resolve_color(n["color"], mcolors) if n.get("color") else mcolors["accent"]
    t["notification.css"] = {
        "line": f"border: 0 solid {n_color}; border-top: 4px solid {n_color};",
        "flat": "border: none;",
        "bordered": f"border: 1px solid {n_color};",
    }[n.get("kind", "line")]

    # --- Window borders
    wb = settings["window_borders"]
    title, title_text, border = title_colors(wb, style, theme)
    top, bottom = pal.title_gradient(title, wb["title_gradient"] / 100)
    unfocused_depth_ = settings["style"].get("unfocused_depth", 70) / 100
    unfocused_top = pal.title_gradient(title, wb["title_gradient"] / 100 * unfocused_depth_)[0]
    unfocused = title  # unfocused: its gradient faded by Unfocused depth, ending on the same colour
    _add_colors(t, "wb.", {
        "title": title, "title_top": top, "title_bottom": bottom, "text": title_text,
        "unfocused_top": unfocused_top,
        "border": border, "unfocused": unfocused,
        "unfocused_text": pal.mix(title_text, unfocused, 0.4),
    })
    # [title_bar] bottom_line: a line where the title bar meets the menu bar or
    # toolbar (xl_cheese: a glass bar needs one); unfocused, faded toward the
    # bar as its gradient is. "" = none
    line = style.title_bar.get("bottom_line")
    if line:
        line = sty._resolve_color(line, {**theme, "title_bar": title})
        t["wb.bottom_line"], t["wb.bottom_line_unfocused"] = line, pal.mix(unfocused, line, unfocused_depth_)
    else:
        t["wb.bottom_line"] = t["wb.bottom_line_unfocused"] = ""
    height = wb["title_bar_height"]
    btn_h = min(ctl, height - 10)
    t["wb.height"] = str(height)
    t["wb.height_inner"] = str(height - 1)  # GTK min-height excludes the 1px bottom border
    t["wb.border_width"] = str(wb["border_width"])
    t["wb.button_h"] = str(btn_h)
    t["wb.button_w"] = str(round(btn_h * 1.12))
    t["wb.button_layout"] = LAYOUTS[wb["button_layout"]]
    t["wb.button_style"] = wb["button_style"]
    t["unfocused_depth"] = f"{unfocused_depth:g}"
    t["wb.button_glyphs"] = wb["button_glyphs"] or ""      # "" = the style's own set
    t["wb.button_spacing"] = "" if wb.get("button_spacing") is None else str(wb["button_spacing"])
    t["wb.button_roundness"] = str(titlebuttons.roundness(wb["button_style"], wb["button_roundness"],
                                                          g["roundness"]))
    # the window's corners: your Window roundness, else Global's (as r2)
    wr = wb.get("window_roundness")
    t["wb.r"] = (str(shape.window_radius(shape.radius(wr, ctl))) if wr is not None else t["r2"])
    # the bottom corners: rounded only where the toolkit can (GTK 4 trims a
    # window's contents to its shape; GTK 3 rounds a window's own background)
    rb = ROUND_BOTTOM_READY and wb.get("round_bottom")
    t["wb.r_bottom"] = t["wb.r"] if rb else "0"
    t["wb.bottom3.css"] = _round_bottom(t["wb.r"], 3) if rb else ""
    t["wb.bottom4.css"] = _round_bottom(t["wb.r"], 4) if rb else ""
    t.update(metacity.tokens(t))
    # Title buttons and headerbar buttons sit on the title bar. With the title
    # bar's own colours, their faces come from a palette built on those (wbp.*),
    # so a hover face isn't light on a dark title bar; otherwise wbp = the theme.
    if title != theme["header"] or title_text != theme["text"]:
        wb_pal = _derive(face_style, g["accent"], title, title_text, hover)
    else:
        wb_pal = theme
    _add_colors(t, "wbp.", wb_pal)
    _add_gradients(t, "wbp.", wb_pal, amount)
    _add_widgets(t, "wbp.", style, wb_pal, depth, amount)
    # the line under header bars: the style's dividers when it sets them (on
    # the title bar's own colors), else the window border color as before
    t["wb.line"] = (sty._resolve_color(style.dividers, wb_pal) if style.dividers else t["wb.border"])
    t["wb.line_unfocused"] = t["wb.line"]
    if t["wb.bottom_line"]:          # the style's bottom line, on header bars too
        t["wb.line"], t["wb.line_unfocused"] = t["wb.bottom_line"], t["wb.bottom_line_unfocused"]
    for state in ("", "hover_", "pressed_"):
        _linked_ltr(t, "wbp.w.", state)
    # The suggested button on a header bar: its border and edge layers. When the
    # accent is close to the title bar's colour (xl-Classic Dark: a blue bar, a
    # blue accent), the accent's own darker border barely shows on the bar and
    # the button looked washed out beside the others: it takes the title-bar
    # buttons' border and edges then, keeping its accent face.
    near = _near_colour(g["accent"], title)
    src = "wbp.w.button." if near else "wbp.w.suggested."
    for k in ("border", "hover_border", "pressed_border", "shadow", "hover_shadow", "pressed_shadow"):
        t["wbp.sug." + k] = t[src + k]
    # the header bar's top highlight, on the title bar's own colour (Mint-Y's
    # base worked it out from the window background: a pale line on a dark bar)
    key = "highlight_dark" if pal.is_dark(wb_pal) else "highlight"
    hl = style.title_bar.get(key, sty.TITLE_BAR_KEYS[key])
    t["wb.highlight_alpha"] = f"{hl:g}"
    t["wb.highlight"] = f"inset 0 1px {pal.rgba('#FFFFFF', hl)}" if hl > 0 else "none"
    # windows Cinnamon decorates (Muffin 6): the window border's top and the
    # title bar's sides are drawn inside the title bar as inset lines, over
    # it as the metacity theme drew them, so its height and buttons don't move;
    # the highlight just under the top line
    bw = int(t["wb.border_width"])
    for name, colour in (("focused", t["wb.border"]), ("unfocused", t["wb.border_unfocused"])):
        parts = [f"inset 0 {bw}px {colour}", f"inset {bw}px 0 {colour}", f"inset -{bw}px 0 {colour}"] if bw else []
        if hl > 0:
            parts.append(f"inset 0 {bw + 1}px {pal.rgba('#FFFFFF', hl)}")
        line = t["wb.bottom_line" if name == "focused" else "wb.bottom_line_unfocused"]
        if line:
            parts.append(f"inset 0 -1px {line}")
        t[f"wb.ssd_title_{name}"] = ", ".join(parts) or "none"
    _title_button_colors(t, style, theme, amount)
    # the style's face shape, for title buttons drawn outside the CSS (SVG faces)
    t["style.gradient_shape"] = style.gradient_shape
    t["style.split_step"] = str(style.split_step)
    t["style.glass_return"] = str(style.glass_return)
    t["style.inverted_edge"] = str(style.inverted_edge)
    t["style.inverted_glow"] = str(style.inverted_glow)
    t["style.inverted_shade"] = str(style.inverted_shade)
    t.update(titlebuttons.tokens(t))

    # --- Terminal
    term = settings["terminal"]
    tc = pal.terminal_colors(theme, term["bg"] if term["separate_colors"] else None,
                             term["text"] if term["separate_colors"] else None)
    _add_colors(t, "term.", tc)
    # Velocitty's terminal background, see-through (cheeselooks/velocitty.py)
    t["term.velocitty_opacity"] = str(term.get("velocitty_opacity", 100))

    # --- Details
    d = settings["details"]
    tip = d["tooltips"]
    tip_bg = tip["bg"] if tip["custom"] and tip["bg"] else theme["menu_bg"]
    # a tooltip color of your own with the text left to the theme: the theme's
    # text if it reads there, else its background color (a light tooltip on a
    # dark theme kept the light text, and the tooltip went blank: xl-Cakewalk Dark)
    tip_text = (tip["text"] if tip["custom"] and tip["text"] else
                max((theme["text"], theme["bg"]), key=lambda c: pal.contrast(c, tip_bg))
                if pal.contrast(theme["text"], tip_bg) < 4.5 else theme["text"])
    _add_colors(t, "tooltip.", {"bg": tip_bg, "text": tip_text})
    sb = d["scrollbars"]
    if sb["custom"]:
        mode = sb["mode"]
    else:
        mode = "classic" if overlay_scrollbars is False else "overlay"
    sb_width = 6 if mode == "overlay" else 10
    if sb["custom"] and sb.get("width") is not None:     # yours, in either mode
        sb_width = sb["width"]
    t["scrollbar.mode"] = mode
    t["scrollbar.width"] = str(sb_width)
    sb_round = sb["roundness"] if sb["custom"] else 100
    # The thumb sits inside a 4px clear border (Mint-Y's spacing) and the radius
    # applies to that outer edge, so add the border for the thumb to get it.
    t["scrollbar.r"] = str(shape.radius(sb_round, sb_width) + SCROLL_SLIDER_BORDER)
    # the thin overlay line (4px wide, 1px border) when not hovered
    t["scrollbar.indicator_r"] = str(shape.radius(sb_round, 4) + 1)
    sl = d["sliders"]["roundness"] if d["sliders"]["custom"] else 100
    t["slider.handle_r"] = str(shape.radius(sl, 16))
    t["slider.track_r"] = str(shape.radius(sl, 4))
    sw = d["switches"]["roundness"] if d["switches"]["custom"] else 100
    t["switch.r"] = str(shape.radius(sw, 22))
    t["switch.knob_r"] = str(shape.radius(sw, 18))
    fr = d["focus_ring"]
    # The default is subtle, like Mint-Y: 1px dashed, text colour at 25%. Each
    # setting changes only itself (a colour keeps the dashes; width 0 = off).
    custom = fr["custom"]
    color = focus_color(fr, style, theme)
    width = fr["width"] if custom else 1
    ring_style = fr["style"] if custom else "dashed"
    t["focus.ring"] = pal.rgba(color, 1.0) if color else pal.rgba(theme["text"], 0.25)
    # on selected rows (the accent): your colour blended two-thirds into the
    # selection, so a ring that's quiet on buttons isn't a bright outline there
    t["focus.ring_selected"] = (pal.mix(theme["select"], color, 0.35) if color
                                else pal.rgba(theme["accent_fg"], 0.35))
    t["focus.width"] = str(width)
    t["focus.style"] = ring_style if width else "none"

    # --- Integration
    t["adw.accent_name"] = nearest_adw_accent(theme["accent"])
    _add_face_gradients(t, style)      # again, for the panel, menu and title-bar tokens
    _title_gradient(t, style)
    t.update(xfwm.tokens(t))           # XFCE's window borders (xfwm4), from the title bar's tokens
    t["lists.css"], t["lists4.css"] = _lists_css(g["roundness"], int(t["r"]), t["frame"],
                                                 (t["w.sidebar_row.hover_ring"], t["w.sidebar_row.selected_ring"]),
                                                 (t["w.sidebar_row.hover_g4_ring"], t["w.sidebar_row.selected_ring"]),
                                                 (t.get("w.sidebar_row.hover_lines", "none"),
                                                  t.get("w.sidebar_row.selected_lines", "none")))
    # the destructive button's border: the style's own (destructive = { border = ... }),
    # else a step darker than its face, as Mint-Y
    d_border = style.widgets.get("destructive", {}).get("border")
    t["destructive_border"] = (sty._resolve_color(d_border, theme) if d_border
                               else pal.darker(theme["destructive"], 0.14))
    # hover and pressed: the same border, set outright as the suggested
    # button's are (left unset, the plain buttons' hover border showed through)
    t["destructive_hover_border"] = t["destructive_pressed_border"] = t["destructive_border"]
    # Cinnamon's right-click and applet menus: by Menu-item roundness (see
    # menu.pop_*); Cinnamon leaves 1em (about 10px) at their ends already
    side, end = int(t["menu.pop_side"]), int(t["menu.pop_end"])
    t["popup_items.css"] = ((f".popup-menu-content {{ padding-left: {side}px; padding-right: {side}px; }}\n"
                             if side else "")
                            + (f".popup-menu-content {{ padding-top: {end}px; padding-bottom: {end}px; }}\n"
                               if end > 10 else "")
                            + f".popup-menu-item {{ border-radius: {t['menu.pop_item_r']}px; }}")
    # every shadow at the unfocused strength, for :backdrop rules (bd.<token>)
    for k in [k for k in t if ("shadow" in k or "outer" in k)
              and not k.startswith("bd.")]:
        t["bd." + k] = pal.scale_shadow(t[k], unfocused_depth)
    return t


# Global Roundness at or below this: menu items and sidebar rows are square and
# full width (sidebars with divider lines, as Mint-Y); above it, rounded, with a
# little space at the sides so a rounded hover doesn't touch the menu's edges.
SQUARE_LISTS_AT = 30


# Round bottom corners is on the back burner (docs/dev/design-spec.md, roadmap):
# the switch is hidden in the settings app and a saved "on" is ignored, so
# nobody is left with it stuck on. True brings both back.
ROUND_BOTTOM_READY = False

# Pieces that paint their own background into a window's bottom corners, by
# toolkit: (selector, corners). A sidebar is rounded with the scroller, viewport
# and list inside it (each paints); a tree view isn't (it draws every row with
# its own style, so its rows would round too: Nemo's sidebar).
_SIDEBAR_PARTS = ("{s}", "{s} scrolledwindow", "{s} viewport", "{s} list")
_SIDEBARS = {
    "left": (".sidebar:dir(ltr)", ".sidebar.left", "placessidebar:dir(ltr)", ".navigation-sidebar:dir(ltr)"),
    "right": (".sidebar:dir(rtl)", ".sidebar.right", "placessidebar:dir(rtl)", ".navigation-sidebar:dir(rtl)"),
}
_BOTTOM_PIECES = {
    3: ("actionbar",                        # GtkActionBar (Drawing, dialogs)
        "evview"),                          # Xreader's page view
    4: ("actionbar > revealer > box",),
}
_SQUARE_STATES = {3: ("maximized", "tiled", "fullscreen"),
                  4: ("maximized", "fullscreen", "tiled", "tiled-left", "tiled-right", "tiled-bottom")}


# a header bar's suggested button takes the title-bar buttons' border and
# edges when the accent is near the title bar's colour: the same hue (within
# NEAR_HUE degrees, both coloured) and not far in lightness (contrast below
# NEAR_CONTRAST), or nearly the same colour whatever the hue
NEAR_HUE, NEAR_CONTRAST = 20, 2.0


def _near_colour(a: str, b: str) -> bool:
    import colorsys
    c = pal.contrast(a, b)
    if c < 1.15:
        return True
    ha, _la, sa = colorsys.rgb_to_hls(*(v / 255 for v in pal.to_rgb(a)))
    hb, _lb, sb = colorsys.rgb_to_hls(*(v / 255 for v in pal.to_rgb(b)))
    dh = abs(((ha - hb + 0.5) % 1) - 0.5) * 360
    return sa > 0.15 and sb > 0.15 and dh < NEAR_HUE and c < NEAR_CONTRAST


def menu_hover_boost(opacity: int) -> float:
    """How much farther the main menu's hover steps from the menu's colour at
    this Menu opacity (%): 1 from 99% up, growing evenly to 2.8 at 30%."""
    return 1 + 1.8 * max(0.0, 0.99 - opacity / 100) / 0.69


HOVER_TEXT_CONTRAST = 7.0     # a boosted hover keeps its text at least this readable (WCAG AAA)


def _boost_hover(color: str, bg: str, fg: str, boost: float) -> str:
    """The hover stretched up to `boost` times from `bg`, as far as its text
    stays readable on it: HOVER_TEXT_CONTRAST, or the unboosted hover's
    contrast if that was already lower."""
    floor = min(HOVER_TEXT_CONTRAST, pal.contrast(_flat(color, bg), fg))
    k = boost
    while k > 1:
        out = _stretch(color, bg, k)
        if pal.contrast(_flat(out, bg), fg) >= floor:
            return out
        k = max(1.0, k - 0.05)
    return color


def _flat(color: str, bg: str) -> str:
    """color as it shows on bg (an rgba colour blended over it)."""
    m = re.match(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)", color)
    if not m:
        return color
    a, under = float(m.group(4)), pal.to_rgb(bg)
    return pal.from_rgb(*(int(m.group(i + 1)) * a + under[i] * (1 - a) for i in range(3)))


def _stretch(color: str, frm: str, k: float) -> str:
    """color's step from `frm`, k times as long, channel by channel (kept within 0-255)."""
    if k == 1:
        return color
    m = re.match(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)", color)
    if m:          # a see-through hover (Minted's shade): k times as strong
        return f"rgba({m.group(1)}, {m.group(2)}, {m.group(3)}, {min(1.0, float(m.group(4)) * k):.3g})"
    c, a = pal.to_rgb(color), pal.to_rgb(frm)
    return pal.from_rgb(*(round(min(255, max(0, a[i] + (c[i] - a[i]) * k))) for i in range(3)))


def _shift(color: str, frm: str, to: str) -> str:
    """color moved by as much as `to` differs from `frm`, channel by channel:
    the same step from a different background."""
    c, a, b = pal.to_rgb(color), pal.to_rgb(frm), pal.to_rgb(to)
    return pal.from_rgb(*(min(255, max(0, c[i] + b[i] - a[i])) for i in range(3)))


def _round_bottom(r: str, gtk: int) -> str:
    """Neither GTK 3 nor a plain GTK 4 window trims its contents to its
    rounded corners, so the pieces that paint their own background into a
    bottom corner would square it again: they round that corner too. Emitted
    only with Round bottom corners on, so the switch off leaves every other
    radius alone."""
    corners = {side: [p.format(s=s) for s in sels for p in _SIDEBAR_PARTS] for side, sels in _SIDEBARS.items()}
    for piece in _BOTTOM_PIECES[gtk]:
        corners["left"].append(piece)
        corners["right"].append(piece)
    out = []
    for side, sels in corners.items():
        out.append(",\n".join(f"window.csd {x}" for x in sels) + f" {{\n  border-bottom-{side}-radius: {r}px; }}")
    every = dict.fromkeys(corners["left"] + corners["right"])
    sq = ",\n".join(f"window.csd.{m} {x}" for m in _SQUARE_STATES[gtk] for x in every)
    out.append(f"{sq} {{\n  border-bottom-left-radius: 0; border-bottom-right-radius: 0; }}")
    return "\n".join(out)


def _lists_css(roundness: float, r: int, line: str, rings3: tuple[str, str] = ("none", "none"),
               rings4: tuple[str, str] = ("none", "none"),
               lines: tuple[str, str] = ("none", "none")) -> tuple[str, str]:
    """GTK 3 and GTK 4 rules for menu items (not Cinnamon's) and sidebar rows:
    stack sidebars, the places sidebar of file dialogs (GTK 3's
    placessidebar, GTK 4's navigation-sidebar) and a list in a box of its own
    with the sidebar class (xl-System Settings). Square and edge to edge up to
    Roundness 30; rounded, with a little room at each end, above. Square
    sidebar rows meet the sidebar's own edges, so their hover and selected
    rings keep only the top and bottom lines (lines); menu items keep theirs,
    as some menus have no border of their own (xl_cheese)."""
    places3 = ("filechooser placessidebar.sidebar list row.sidebar-row,\n"
               ".nautilus-window placessidebar.sidebar list row.sidebar-row,\n"
               "placessidebar.sidebar list row.sidebar-row, placessidebar row, box.sidebar > scrolledwindow list > row")
    places4 = "placessidebar .navigation-sidebar > row, .navigation-sidebar > row, box.sidebar > scrolledwindow list > row"
    if roundness <= SQUARE_LISTS_AT:
        g3 = ("menu menuitem, .menu menuitem { margin: 0; border-radius: 0; }\n"
              "stacksidebar.sidebar row, stacksidebar.sidebar row:hover, stacksidebar.sidebar row:selected,\n"
              "stacksidebar row, stacksidebar row:hover, stacksidebar row:selected {\n"
              "  margin: 0; border-radius: 0; box-shadow: inset 0 -1px " + line + "; }\n"
              + places3 + " { margin: 0; border-radius: 0; }")
        g4 = ("popover.menu > contents { padding-left: 0; padding-right: 0; }\n"
              "popover.menu modelbutton { margin: 0; border-radius: 0; }\n"
              "stacksidebar.sidebar row, stacksidebar.sidebar row:hover, stacksidebar.sidebar row:selected,\n"
              "stacksidebar row, stacksidebar row:hover, stacksidebar row:selected {\n"
              "  margin: 0; border-radius: 0; box-shadow: inset 0 -1px " + line + "; }\n"
              + places4 + " { margin: 0; border-radius: 0; }")
    else:
        # rounded rows float in the list: no dividers (said outright, so the
        # square version's lines don't show through from another theme underneath)
        rows = ("stacksidebar.sidebar row, stacksidebar.sidebar row:hover, stacksidebar.sidebar row:selected,\n"
                "stacksidebar row, stacksidebar row:hover, stacksidebar row:selected {\n"
                f"  margin: 2px 6px; border-radius: {r}px; box-shadow: none; }}")
        g3 = (f"menu menuitem, .menu menuitem {{ margin: 0 2px; border-radius: {r}px; }}\n" + rows + "\n"
              + places3 + f" {{ margin: 1px 6px; border-radius: {r}px; }}")
        g4 = (f"popover.menu > contents {{ padding-left: 8px; padding-right: 8px; }}\n"
              f"popover.menu modelbutton {{ margin: 0 2px; border-radius: {r}px; }}\n" + rows + "\n"
              + places4 + f" {{ margin: 1px 6px; border-radius: {r}px; }}")
    # a stack sidebar's hovered and selected rows: the style's sidebar_row line
    # too (with the divider, when square)
    square = roundness <= SQUARE_LISTS_AT

    def ringed(rings: tuple[str, str], places: str) -> str:
        out = []
        for state, ring, edge in zip(("hover:not(:selected)", "selected"), rings, lines):
            if square and edge != "none":
                ring = edge                       # square: no sides against the sidebar's edges
            parts = [x for x in ((f"inset 0 -1px {line}" if square else None),
                                 (ring if ring != "none" else None)) if x]
            out.append(f"stacksidebar.sidebar row:{state}, stacksidebar row:{state} "
                       f"{{ box-shadow: {', '.join(parts) or 'none'}; }}")
            if square and edge != "none":
                sel = ",\n".join(f"{x.strip()}:{state}" for x in places.replace("\n", " ").split(","))
                out.append(f"{sel} {{ box-shadow: {ring}; }}")
        return "\n".join(out)
    g3, g4 = g3 + "\n" + ringed(rings3, places3), g4 + "\n" + ringed(rings4, places4)
    note = "/* Menu items and sidebar rows: square below Roundness " + str(SQUARE_LISTS_AT + 1) + " (tokens._lists_css) */\n"
    return note + g3 + "\n", note + g4 + "\n"


def _linked_ltr(t: dict[str, str], prefix: str, state: str) -> None:
    """A joined group's share per button (GTK boxes paint left to right), from
    the window's palette ("w.") or the title bar's ("wbp.w.", header bars)."""
    inset = t[f"{prefix}linked.{state}inset_shadow"]
    both = ", ".join(x for x in (inset, t[f"{prefix}linked.outer"]) if x and x != "none") or "none"
    for pos in ("first", "middle", "last", "only"):
        t[f"{prefix}linked.ltr_{state}{pos}_shadow"] = titlebuttons._group_shadow(both, pos)


def _title_button_colors(t: dict[str, str], style: sty.Style, theme: dict[str, str], amount: float) -> None:
    """[title_buttons]: the window buttons' own colours (tbtn.*; "" = unset), read
    against the theme's palette. Each face gets a gradient pair and a glyph
    colour that reads on it (your glyph, else the better of the title text and
    the theme's text)."""
    tb = style.title_buttons

    def ev(key: str) -> str:
        v = tb.get(key)
        if not v:
            return ""
        return theme[v] if v in theme else (v if pal.is_hex(v) else render.evaluate(v, theme))
    glyph = ev("glyph")
    candidates = (t["wb.text"], theme["text"], theme["accent_fg"])
    base = ev("color")
    # with only a face colour, hover and pressed follow it (as the palette's own
    # button hover and pressed face follow the button)
    defaults = {"hover_color": render.evaluate(f"lift({base}, 0.06)", theme) if base else "",
                "pressed_color": pal.darker(base, 0.12) if base else ""}
    for key in ("color", "hover_color", "pressed_color"):
        c = ev(key) or defaults.get(key, "")
        t[f"tbtn.{key}"] = c
        if c:
            top, bottom = pal.gradient(c, amount) if key != "pressed_color" else (c, c)
            t[f"tbtn.{key}_top"], t[f"tbtn.{key}_bottom"] = top, bottom
            t[f"tbtn.{key}_fg"] = glyph or max(candidates, key=lambda x: pal.contrast(x, c))
    t["tbtn.border"] = ev("border")
    t["tbtn.hover_border"] = ev("hover_border") or t["tbtn.border"]
    t["tbtn.glyph"] = glyph
    ch = tb.get("close_hover", "accent")
    t["tbtn.close_hover"] = ch if ch in ("accent", "hover") else ev("close_hover")
    if t["tbtn.close_hover"] not in ("accent", "hover"):
        c = t["tbtn.close_hover"]
        t["tbtn.close_hover_top"], t["tbtn.close_hover_bottom"] = pal.gradient(c, amount)
        t["tbtn.close_hover_fg"] = max(candidates, key=lambda x: pal.contrast(x, c))
        t["tbtn.close_pressed"] = pal.darker(c, 0.12)


def _panel_shape_css(t: dict[str, str], panel: dict) -> str:
    """The panel bar in the style's [panel] gradient_shape. "inverted" can't be
    four stops in Cinnamon (St draws two colours, and one shadow), so it's
    approximated (xl_cheese picked it from simulations): a soft glow fading
    down from the top edge (the shadow, as deep as inverted_edge, as bright as
    inverted_glow), the two-colour gradient turned over, and a 1px line along
    the bottom at half of inverted_shade. Top and bottom panels; side panels
    keep the smooth gradient."""
    # what the settings app's drawn panel uses, the same either way
    t["panel.bar_top"], t["panel.bar_bottom"] = t["panel.panel_top"], t["panel.panel_bottom"]
    t["panel.bar_shadow"], t["panel.bar_line"] = "none", "transparent"
    if panel.get("gradient_shape", "smooth") != "inverted":
        return "/* panel bar: smooth */"
    edge, glow, shade = (float(panel.get(k, v)) for k, v in pal.INVERTED_DEFAULTS.items())
    op = float(t["panel.opacity"])
    top, bottom = t["panel.panel_top"], t["panel.panel_bottom"]
    b = max(2, round(edge * int(t["panel.height"])))       # the glow's depth in px
    lift = b + b // 2                                       # as panelmarker's glow, from the top
    glow_c = pal.rgba(pal.lighter(top, glow), op)
    line = pal.rgba(pal.darker(bottom, shade / 2), op)
    t["panel.bar_top"], t["panel.bar_bottom"] = bottom, top
    t["panel.bar_shadow"] = f"inset 0 {lift}px {b}px -{b}px {glow_c}"
    t["panel.bar_line"] = line
    return ("/* panel bar: inverted (a soft top glow, the gradient turned over, a 1px bottom line) */\n"
            ".panel-top, .panel-bottom {\n"
            f"  background-gradient-start: rgba({pal.rgb_triplet(bottom)}, {op:g});\n"
            f"  background-gradient-end: rgba({pal.rgb_triplet(top)}, {op:g});\n"
            f"  border-bottom: 1px solid {line};\n"
            f"  box-shadow: inset 0 {lift}px {b}px -{b}px {glow_c}; }}\n"
            # a bottom panel's dividing line toward the windows, which the shadow drew
            f".panel-bottom {{ border-top: 1px solid {pal.rgba(t['panel.border'], 0.8)}; }}")


def _invert_panel_buttons(t: dict[str, str], panel: dict) -> str:
    """Panel buttons drawn as the inverted panel bar (xl_cheese: "exactly the
    same as the panel"): each face's two colours turned over, a soft glow from
    the top edge as its one shadow (in place of the style's edge layers: St
    has room for one), and a 1px bottom border at half of inverted_shade. The
    focused window's marker still takes the shadow when the style has one.
    Changes the panel_button tokens; returns the bottom border rules."""
    w = "panel.w.panel_button."
    t["panel.pb_glow"] = t["panel.pb_hover_glow"] = "none"           # the settings app's drawn panel
    t["panel.pb_line"], t["panel.pb_hover_line"] = t[w + "border"], t[w + "hover_border"]
    if panel.get("gradient_shape", "smooth") != "inverted":
        return "/* panel buttons: as the style draws them */"
    edge, glow, shade = (float(panel.get(k, v)) for k, v in pal.INVERTED_DEFAULTS.items())
    w = "panel.w.panel_button."
    b = max(2, round(edge * int(t["panel.height"])))
    lift = b + b // 2
    for state in ("color", "hover", "selected"):
        top, bottom = t[f"{w}{state}_top"], t[f"{w}{state}_bottom"]
        t[f"{w}{state}_top"], t[f"{w}{state}_bottom"] = bottom, top
        glow_shadow = f"inset 0 {lift}px {b}px -{b}px {pal.lighter(top, glow)}"
        if state == "color":
            t[f"{w}st_shadow"] = t[f"{w}focus_st_shadow"] = glow_shadow
        elif state == "hover":
            t[f"{w}hover_st_shadow"] = glow_shadow
    line = pal.darker(t[f"{w}color_top"], shade / 2)          # the face's darker colour, now on top
    hover_line = pal.darker(t[f"{w}hover_top"], shade / 2)
    t["panel.pb_glow"], t["panel.pb_hover_glow"] = t[w + "st_shadow"], t[w + "hover_st_shadow"]
    t["panel.pb_line"], t["panel.pb_hover_line"] = line, hover_line
    raised = (".window-list-item-box, .window-list-item-box:running, .window-list-item-box:active,\n"
              ".window-list-item-box:checked, .window-list-item-box:focus,\n"
              ".grouped-window-list-item-box:active, .grouped-window-list-item-box:checked,\n"
              ".grouped-window-list-item-box:focus")
    hovered = (".window-list-item-box:hover, .window-list-item-box:groupFocus,\n"
               ".grouped-window-list-item-box:hover, .applet-box:hover")
    return ("/* panel buttons: inverted, as the panel bar (a soft top glow, the gradient\n"
            "   turned over, a 1px bottom line) */\n"
            f"{raised} {{ border-bottom-color: {line}; }}\n"
            f"{hovered} {{ border-bottom-color: {hover_line}; }}")


def _invert_menu_hovers(t: dict[str, str], panel: dict, item_h: int) -> str:
    """[panel] menu_hover_shape = "inverted": the main menu's hovered items
    (apps, categories, favorites) as the inverted panel bar (xl_cheese): the
    hover's two colours turned over, a soft glow from the top edge as the
    item's shadow (unless menu_hover_edge already draws a line there: St has
    room for one), and a 1px bottom border at half of inverted_shade (the
    items have a clear 1px border already, so nothing moves). Changes the menu
    hover tokens; returns the bottom border rule."""
    t["menu.main_hover_line"] = t["menu.category_line"] = "transparent"   # the settings app's drawn menu
    if panel.get("menu_hover_shape", "smooth") != "inverted":
        return "/* main menu hovers: smooth */"
    edge, glow, shade = (float(panel.get(k, v)) for k, v in pal.INVERTED_DEFAULTS.items())
    b = max(2, round(edge * item_h))
    lift = b + b // 2
    lines = {}
    # each face: its colours turned over, its glow (unless its edge line is set), its bottom line
    for name, ring, edge_key in (("main_hover", "main_hover_ring", "menu_hover_edge"),
                                 ("fav_main_hover", "fav_hover_ring", "menu_hover_edge"),
                                 ("side_hover", "side_hover_ring", "menu_hover_edge"),
                                 ("category", "category_ring", "menu_category_edge")):
        top, bottom = t[f"menu.{name}_top"], t[f"menu.{name}_bottom"]
        t[f"menu.{name}_top"], t[f"menu.{name}_bottom"] = bottom, top
        lightest, darkest = max(top, bottom, key=pal.luminance), min(top, bottom, key=pal.luminance)
        if panel.get(edge_key, "flat") == "flat":
            t[f"menu.{ring}"] = f"inset 0 {lift}px {b}px -{b}px {pal.lighter(lightest, glow)}"
        lines[name] = pal.darker(darkest, shade / 2)
    t["menu.main_hover_line"], t["menu.category_line"] = lines["main_hover"], lines["category"]
    return ("/* main menu hovers and the selected category: inverted, as the panel bar */\n"
            ".menu-application-button-selected, .menu-category-button:hover,\n"
            ".appmenu-category-button:hover, .appmenu-application-button-selected "
            f"{{ border-bottom-color: {lines['main_hover']}; }}\n"
            f".menu-favorites-button:hover {{ border-bottom-color: {lines['fav_main_hover']}; }}\n"
            f".appmenu-sidebar-button:hover {{ border-bottom-color: {lines['side_hover']}; }}\n"
            ".menu-category-button-selected, .menu-category-button-selected:hover,\n"
            ".appmenu-category-button-selected, .appmenu-category-button-selected:hover "
            f"{{ border-bottom-color: {lines['category']}; }}")


def focus_color(fr: dict, style: sty.Style, theme: dict[str, str]) -> str | None:
    """The focus ring's colour: yours (Details), else the style's [focus_ring]
    color worked out from your colors, else None (your text at 25%)."""
    if fr["custom"] and fr["color"]:
        return fr["color"]
    if style.focus_ring.get("color"):
        return sty._resolve_color(style.focus_ring["color"], theme)
    return None


def title_colors(wb: dict, style: sty.Style, theme: dict[str, str]) -> tuple[str, str, str]:
    """The title bar, its text and the window border: yours from Window
    Borders, else what the style works out from your colors ([title_bar]
    color / text / border: xl-Classic's bar follows the accent), else the
    theme's header, text and strong border. A colour on "Follow theme"
    follows the style, so a theme needn't fix one (xl_cheese)."""
    sep = wb["separate_colors"]
    tb = style.title_bar

    def own(key: str) -> str | None:
        return wb[key] if sep and wb[key] else None

    title = own("title_bar") or (sty._resolve_color(tb["color"], theme) if tb.get("color") else theme["header"])
    if own("title_text"):
        text = own("title_text")
    elif tb.get("text"):
        text = sty._resolve_color(tb["text"], theme)
    elif tb.get("color") and not own("title_bar"):
        text = pal.text_on(title, theme["text"], theme["accent_fg"])   # the style's bar: text that reads
    else:
        text = theme["text"]
    border = own("border") or (sty._resolve_color(tb["border"], {**theme, "title_bar": title})
                               if tb.get("border") else theme["border_strong"])
    return title, text, border


def _title_gradient(t: dict[str, str], style: sty.Style) -> None:
    """The title bar's gradient in the style's [title_bar] shape (smooth by
    default), as CSS for header bars, draw ops for Muffin's and Marco's title
    bars and stops for XFCE's: for focused windows, and for unfocused ones the
    same gradient faded by Unfocused depth. Both end exactly on the toolbar /
    menu bar colour, so either blends into what's under it (xl_cheese: a weaker
    gradient used to leave the bottom off that colour, so unfocused bars were flat)."""
    tb = style.title_bar
    shape = (tb.get("gradient_shape", "smooth"), float(tb.get("split_step", 0.4)),
             float(tb.get("glass_return", 0.4)),
             *(float(tb.get(k, v)) for k, v in pal.INVERTED_DEFAULTS.items()))
    for key, top in (("focused", t["wb.title_top"]), ("unfocused", t["wb.unfocused_top"])):
        css, stops, ops = _title_run(top, t["wb.title_bottom"] if key == "focused" else t["wb.unfocused"], shape,
                                     int(t.get("wb.border_width", 0)))
        if key == "focused":
            t["wb.title_grad"], t["wb.title_stops"] = css, stops
        else:
            t["wb.unfocused_grad"], t["wb.unfocused_stops"] = css, stops
        line = t.get("wb.bottom_line" if key == "focused" else "wb.bottom_line_unfocused")
        if line:          # Marco: the bottom line over the bar's last row
            ops += f'\n\t<rectangle color="{line}" x="0" y="height-1" width="width" height="1" filled="true"/>'
        t[f"wb.ops.titlebar_{key}"] = ops


def _title_run(top: str, bottom: str, shape: tuple, bw: int = 0) -> tuple[str, str, str]:
    """(CSS, "offset:colour" stops for xfwm.py, metacity draw ops) for one title bar gradient.
    The draw ops start below the window's top border (bw), as a header bar's
    does: Marco's title bar piece reaches the frame's top, and the border
    drawn over it hid the gradient's first row (xl_cheese: Bottoms Up's bright
    inverted edge all but disappeared)."""
    if top == bottom:
        stops = [(0.0, top), (1.0, bottom)]
        css = f"image({top})"
    elif shape[0] == "inverted":
        # one run, as the panel (xl_cheese): the bright top edge fades into a
        # dip, and the dip climbs all the way to the toolbar / menu bar colour,
        # so a header bar blends into what's under it. The dip is as far below
        # that colour as the title bar's top colour is above it (Title bar
        # gradient sets the strength); no dark bottom edge.
        stops = pal.inverted_run(top, bottom, shape[3], shape[4])
        css = pal.stops_css(stops)
    else:
        css = pal.gradient_css(top, bottom, *shape)
        stops = pal.gradient_stops(top, bottom, *shape)

    def grad(y: str, h: str, a: str, b: str) -> str:
        return (f'<gradient type="vertical" x="0" y="{y}" width="width" height="{h}">'
                f'<color value="{a}"/><color value="{b}"/></gradient>')
    def at(o: float) -> str:
        span = f"(height-{bw})" if bw else "height"
        if o == 0:
            return str(bw)
        if o == 1:
            return "height"
        return f"{bw}+{span}*{round(o * 100)}/100" if bw else f"height*{round(o * 100)}/100"
    # metacity gradients have evenly spaced colours, so each stretch between
    # two stops is a gradient of its own (a step: two stops at one place)
    ops = "\n\t".join(grad(at(a), f"{at(b)}-({at(a)})" if at(a) != "0" else at(b), ca, cb)
                       for (a, ca), (b, cb) in zip(stops, stops[1:]) if b > a)
    if bw:      # the strip under the top border, in the top colour (it shows past the corners' curve)
        ops = f'<rectangle color="{stops[0][1]}" x="0" y="0" width="width" height="{bw}" filled="true"/>\n\t' + ops
    return css, " ".join(f"{o:g}:{c}" for o, c in stops), ops


def warnings(settings: dict) -> list[str]:
    """Readability warnings for every area that has its own colors."""
    g = settings["global"]
    theme = pal.derive(g["accent"], g["bg"], g["text"])
    notes = pal.readability_warnings(theme, "Theme")
    p = settings["panel"]
    if p["separate_colors"]:
        pc = pal.derive(p["accent"] or g["accent"], p["bg"] or g["bg"], p["text"] or g["text"])
        notes += pal.readability_warnings(pc, "Panel")
    if p["menu_opacity"] < 80:
        notes.append("Menus are quite see-through; window text behind them may make menu text harder to read.")
    wb = settings["window_borders"]
    if wb["separate_colors"] and wb["title_bar"] and wb["title_text"]:
        if pal.contrast(wb["title_bar"], wb["title_text"]) < 4.5:
            notes.append("Title text is hard to read on the title bar.")
    term = settings["terminal"]
    if term["separate_colors"] and term["bg"] and term["text"]:
        if pal.contrast(term["bg"], term["text"]) < 4.5:
            notes.append("Terminal text is hard to read on the terminal background.")
    return notes
