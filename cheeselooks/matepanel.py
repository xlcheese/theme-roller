"""MATE's panel, from the Panel & Menu settings.

mate-panel is a GTK 3 app: the panel is a PanelToplevel with the classes
.mate-panel-menu-bar (and .gnome-panel-menu-bar), its window list buttons are
#tasklist-button, the launchers and the menu button plain buttons (xl_cheese's
GTK Inspector, Mint MATE 27 beta). The base theme, made from Mint-Y, already
styles them in Mint-Y's way (a near-black panel worked out from the text
colour); these rules come after it and use the panel's own colour, opacity,
gradient and the style's panel buttons instead.

Unlike Cinnamon's St, GTK draws gradients with any number of stops, so the
panel buttons take the style's whole gradient shape (xl-Gummy's glass, the
split step) and an inverted panel bar is drawn exactly, not approximated.
"""

from __future__ import annotations

from . import palette as pal, panelmarker, shape

BAR = ".mate-panel-menu-bar, .gnome-panel-menu-bar"


def _sel(*parts: str) -> str:
    """Each selector part under both panel classes."""
    return ",\n".join(f"{bar} {p}".rstrip() for p in parts
                      for bar in (".mate-panel-menu-bar", ".gnome-panel-menu-bar"))


def _layers(shadow: str) -> list[str]:
    """A box-shadow value split into its layers (commas inside rgba() kept)."""
    if not shadow or shadow == "none":
        return []
    out, depth, cur = [], 0, ""
    for ch in shadow:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return out + [cur.strip()] if cur.strip() else out


def _stops(top: str, bottom: str, shape: str, style, panel: dict, alpha: float = 1.0) -> str:
    edge, glow, shade = (float(panel.get(k, v)) for k, v in pal.INVERTED_DEFAULTS.items())
    if shape == "inverted":
        stops = pal.gradient_stops(top, bottom, "inverted", edge=edge, glow=glow, shade=shade)
    else:
        stops = pal.gradient_stops(top, bottom, shape, style.split_step, style.glass_return,
                                   style.inverted_edge, style.inverted_glow, style.inverted_shade)
    if alpha < 1:
        stops = [(o, pal.rgba(c, alpha)) for o, c in stops]
    return pal.stops_css(stops)


class Flavor:
    """Where one desktop's GTK panel keeps its parts."""

    def __init__(self, bars, task, other, intro, extra="", one_row=False):
        self.bars = bars        # the panel's own classes
        self.one_row = one_row  # the window list lays out rows by its buttons' height
        self.task = task        # a window list button
        self.other = other      # launchers, the menu button, applets
        self.intro = intro      # the comment over the rules
        self.extra = extra      # rules of this panel's own (after the bar)

    def sel(self, *parts: str) -> str:
        return ",\n".join(f"{bar} {p}".rstrip() for p in parts for bar in self.bars)


MATE = Flavor(
    (".mate-panel-menu-bar", ".gnome-panel-menu-bar"), "#tasklist-button", "button:not(#tasklist-button)",
    "MATE's panel: its colour, opacity and gradient, and the style's panel\n   buttons (cheeselooks/matepanel.py)",
    """/* applets that run on their own (the window list, show desktop, the tray…)
   are windows embedded in the panel with the panel's classes, so they paint
   the bar themselves, and painted both its see-through colour and its
   see-through gradient over it: a more opaque band (xl_cheese). The gradient
   alone is the bar, once. */
#PanelPlug {
  background-color: transparent; }
""", one_row=True)

# xfce4-panel (4.18, 4.20): the panel window has .xfce4-panel.panel (and GTK's
# .background); the window buttons are toggle buttons in the .tasklist plugin;
# the other plugins' buttons have names of their own (#whiskermenu-button,
# #launcher-button, #clock-button…). Plugins that run on their own (the tray,
# the sound and power icons) sit in #XfcePanelWindowWrapper, a window embedded
# in the panel with the panel's classes, as MATE's are. The panel draws the
# theme's background only with its Background style "None (use system style)";
# its other styles put their own colour or picture over it.
XFCE = Flavor(
    (".xfce4-panel.panel",), ".tasklist button", "button",
    "XFCE's panel: its colour, opacity and gradient, and the style's panel\n   buttons (cheeselooks/matepanel.py)",
    """/* the bar is its gradient alone, painted once: plugins that run on their
   own (the Whisker menu, the tray, sound, power) are windows embedded in the
   panel with its classes, and paint the bar again where they are; with the
   see-through colour under the gradient, the bar was more opaque than them */
.xfce4-panel.panel, #XfcePanelWindowWrapper {
  background-color: transparent; }
""")


def css(t: dict[str, str], style) -> str:
    """MATE's panel rules."""
    return _panel_css(t, style, MATE)


def xfce_css(t: dict[str, str], style) -> str:
    """XFCE's panel rules."""
    return _panel_css(t, style, XFCE)


def _panel_css(t: dict[str, str], style, f: Flavor) -> str:
    """The rules, from the panel tokens as built (before Cinnamon's inverted
    panel turns its button colours over)."""
    panel = style.panel
    op = float(t["panel.opacity"])
    # the bar and its buttons: the panel's inverted shape when it has one, else
    # the style's own (xl-Gummy's glass on the bar too: St could only do two stops)
    bar_shape = "inverted" if panel.get("gradient_shape") == "inverted" else style.gradient_shape
    button_shape = bar_shape
    w = "panel.w.panel_button."
    pad = t.get(w + "padding", "4")
    # the gap between window list buttons: the style's spacing, as Cinnamon's
    # grouped window list leaves it (a right margin of that size; measured on
    # xl_cheese's xl-Classic panel: 2px), split over the two sides
    spacing = int(t.get(w + "spacing", "2"))
    left, right = spacing // 2, spacing - spacing // 2
    r = int(float(t["panel.r"]))
    marker_kind = t.get(w + "active_marker", "none")
    face_sel, accent = t[w + "selected_color"], t["panel.accent"]
    marker_color = t["panel.accent_press"] if face_sel == accent else accent
    task, other, sel = f.task, f.other, f.sel

    def shadows(border: str, style_shadow: str, marker: bool = False) -> str:
        """The 1px border, the focused window's marker (the style's line or
        glow, as on Cinnamon: GTK takes several shadows, so the button keeps
        its own edges too) and the style's shadow; the first is on top."""
        layers = [f"inset 0 0 0 1px {border}"]
        if marker and marker_kind != "none":
            layers.append(panelmarker.shadow(marker_kind, marker_color, int(t["panel.height"])))
        # the style's inner shadows only: an outer one is drawn around the
        # button's whole box, out in the transparent gap (xl_cheese: a stray
        # shadow on the right of each button; Cinnamon's St draws one shadow,
        # so its panel buttons never had them)
        layers += [x for x in _layers(style_shadow) if x.startswith("inset")]
        return ", ".join(layers)

    def face(state: str) -> str:
        return _stops(t[f"{w}{state}_top"], t[f"{w}{state}_bottom"], button_shape, style, panel)

    # MATE's window list (libwnck) stacks as many rows as the panel's height
    # holds its buttons' minimum height (tasklist.c: n_rows = height /
    # max_height), so a taller panel made two rows (xl_cheese); buttons over
    # half its height keep one. XFCE's has its own Number of rows setting
    one_row = f"\n  min-height: {int(t['panel.height']) // 2 + 1}px;" if f.one_row else ""
    return f"""/* {f.intro} */
{", ".join(f.bars)} {{
  color: {t["panel.text"]};
  background-color: {pal.rgba(t["panel.panel"], op)};
  background-image: {_stops(t["panel.panel_top"], t["panel.panel_bottom"], bar_shape, style, panel, op)}; }}
{f.extra}{sel("menubar")} {{
  background-color: transparent;
  background-image: none; }}
{sel("menubar", "#PanelApplet label", "#PanelApplet image", "label")} {{
  color: {t["panel.text"]}; }}
{sel("menubar > menuitem:hover")} {{
  color: {t[w + "hover_fg"]};
  background-image: {face("hover")};
  border-radius: {t["panel.r"]}px; }}

/* launchers, the menu button and applets (the clock): flat until hovered; the
   border is always 1px (the base theme's hover has "border: none", which made
   the clock 2px smaller on hover and the panel shift, xl_cheese) */
{sel(other)} {{
  color: {t["panel.text"]};
  border: 1px solid transparent;
  border-radius: {t["panel.r"]}px;
  background-color: transparent;
  background-image: none;
  box-shadow: none; }}
{sel(other + ":hover")} {{
  color: {t[w + "hover_fg"]};
  border: 1px solid {t[w + "hover_border"]};
  background-color: {t[w + "hover_color"]};
  background-image: {face("hover")};
  box-shadow: {t[w + "hover_shadow"]}; }}
{sel(other + ":checked", other + ":active")} {{
  color: {t[w + "selected_fg"]};
  border: 1px solid {t[w + "selected_border"]};
  background-color: {t[w + "selected_color"]};
  background-image: {face("selected")};
  box-shadow: {t[w + "pressed_shadow"]}; }}

/* window list: every button is a window, raised as the style draws them.
   The gap: libwnck places its buttons itself and ignores CSS margins
   (tested on a real mate-panel), so each side has a transparent border of
   half the gap, the background stops inside it, and the visible 1px
   border is an inset shadow. The corners are widened by the same amount so
   the drawn shape keeps the panel's roundness. */
{sel(task)} {{
  color: {t[w + "color_fg"]};
  font-weight: {t["panel.label_weight"]};
  padding: 0 {pad}px;{one_row}
  border-style: solid;
  border-color: transparent;
  border-width: 0 {right}px 0 {left}px;
  border-top-left-radius: {r + left}px {r}px;
  border-top-right-radius: {r + right}px {r}px;
  border-bottom-left-radius: {r + left}px {r}px;
  border-bottom-right-radius: {r + right}px {r}px;
  background-clip: padding-box;
  background-color: {t[w + "color"]};
  background-image: {face("color")};
  box-shadow: {shadows(t[w + "border"], t[w + "shadow"])};
  transition-duration: {t["hover_out_ms"]}ms; }}
{sel(task + ":hover")} {{
  color: {t[w + "hover_fg"]};
  border-color: transparent;
  background-color: {t[w + "hover_color"]};
  background-image: {face("hover")};
  box-shadow: {shadows(t[w + "hover_border"], t[w + "hover_shadow"])};
  transition-duration: {t["hover_in_ms"]}ms; }}
{sel(task + ":checked", task + ":active", task + ":checked:hover")} {{
  color: {t[w + "selected_fg"]};
  font-weight: {t["panel.label_weight_focus"]};
  border-color: transparent;
  background-color: {t[w + "selected_color"]};
  background-image: {face("selected")};
  box-shadow: {shadows(t[w + "selected_border"], t[w + "shadow"], marker=True)}; }}
{sel(task + " label", task + " image", task + ":checked label", task + ":active label")} {{
  color: inherit; }}
"""


def menu_css(t: dict[str, str], style) -> str:
    """Mint's menu on MATE, from the menu tokens (built after the panel's)."""
    m = "#mintmenu"
    b = "menu.w.button."

    def grad(top: str, bottom: str) -> str:      # the style's gradient shape (xl-Gummy's glass)
        return _stops(t[top], t[bottom], style.gradient_shape, style, style.panel)
    return f"""/* Mint's menu on MATE (mintmenu): its window is named mintmenu, its
   entries are flat buttons (the selected category a raised one), so its
   hovers look like buttons, as stock MATE's: here in the panel's colours,
   as Cinnamon's and Whisker's menus take them (xl_cheese: it kept Global's).
   Its roundness and opacity can't come from a theme: mintmenu's window has
   no see-through (RGBA) visual, so corners and opacity would paint solid. */
{m} {{
  color: {t["menu.text"]};
  background-color: {t["menu.menu_bg"]};
  background-image: none; }}
{m} viewport, {m} scrolledwindow, {m} notebook, {m} notebook > stack, {m} eventbox, {m} box, {m} grid {{
  background-color: transparent;
  background-image: none; }}
{m} label {{
  color: inherit; }}
{m} separator {{
  background-color: {pal.mix(t["menu.menu_bg"], t["menu.text"], 0.112)}; }}
{m} entry {{
  color: {t["menu.text"]};
  background-color: {t["menu.base"]};
  background-image: none;
  border-color: {t["menu.w.entry.border"]}; }}
{m} button {{
  color: {t["menu.text"]};
  border: 1px solid {t[b + "border"]};
  border-radius: {t["menu.item_r"]}px;
  background-color: {t["menu.button"]};
  background-image: {grad("menu.button_top", "menu.button_bottom")};
  box-shadow: {t[b + "shadow"]}; }}
{m} button.flat {{
  border-color: transparent;
  background-color: transparent;
  background-image: none;
  box-shadow: none; }}
{m} button:hover, {m} button.flat:hover {{
  color: {t[b + "hover_fg"]};
  border-color: {t[b + "hover_border"]};
  background-color: {t[b + "hover_color"]};
  background-image: {grad(b + "hover_top", b + "hover_bottom")};
  box-shadow: {t[b + "hover_shadow"]}; }}
{m} button:active, {m} button.flat:active, {m} button:checked {{
  color: {t["menu.text"]};
  border-color: {t[b + "pressed_border"]};
  background-color: {t["menu.pressed"]};
  background-image: {grad("menu.pressed_top", "menu.pressed_bottom")};
  box-shadow: {t[b + "pressed_shadow"]}; }}
"""


def _menu_colors(t: dict[str, str], menus: list[str], items: list[str], style) -> str:
    """A GTK popup menu in the panel's menu colours, its hover the style's
    menu item hover, as Cinnamon's applet menus (xl_cheese: on MATE and
    XFCE they kept Global's colours)."""
    def each(sels: list[str], suffix: str) -> str:
        return ",\n".join(s + suffix for s in sels)
    w = "menu.w.menu_item."
    return f"""{each(menus, "")} {{
  color: {t["menu.text"]};
  background-color: {t["menu.menu_bg"]}; }}
{each(menus, " separator")} {{
  background-color: {pal.mix(t["menu.menu_bg"], t["menu.text"], 0.112)}; }}
{each(items, "")} {{
  color: {t["menu.text"]}; }}
{each(items, ":hover")} {{
  color: {t[w + "hover_fg"]};
  background-color: {t[w + "hover_color"]};
  background-image: {_stops(t[w + "hover_top"], t[w + "hover_bottom"], style.gradient_shape, style, style.panel)};
  box-shadow: {t.get(w + "hover_ring", "none")}; }}
{each(items, ":disabled")} {{
  color: {pal.rgba(t["menu.text"], 0.42)}; }}
"""


def menu_items(t: dict[str, str], menus: str, items: str) -> str:
    """A rounded popup menu's items by Menu-item roundness: square and edge to
    edge up to 30, rounded and in from the sides above, with room at the
    menu's ends so a hovered item's corners stay inside the menu's (xl_cheese:
    a square hover stuck out past the rounded corners; tokens menu.pop_*)."""
    return f"""{menus} {{
  padding: {max(4, int(t["menu.pop_end"]))}px {t["menu.pop_side"]}px; }}
{items} {{
  border-radius: {t["menu.pop_item_r"]}px; }}
"""


def xapp_menus_css(t: dict[str, str], style) -> str:
    """Tray icons' menus from Mint's XApp (every desktop), as the panel's."""
    menu = ".xapp-status-icon-menu-window menu"
    return menu_items(t, menu, menu + " menuitem") + _menu_colors(t, [menu], [menu + " menuitem"], style)


def popup_menus_css(t: dict[str, str], f: Flavor, style) -> str:
    """The panel's popup menus at Menu roundness, as Cinnamon's applet menus."""
    r = t["menu.r2"]
    # GTK matches a menu's window as a child of the widget it's attached to, so
    # a plugin's menu sits "in" the panel; MATE also gives an applet menu's own
    # window the panel's classes (both: the first and second forms)
    def both(part: str) -> str:
        return ",\n".join(f"{bar}{part}, {bar} window{part}" for bar in f.bars)
    menus = ",\n".join(f"{bar}.csd menu, {bar} .csd menu" for bar in f.bars)
    items = ",\n".join(f"{bar}.csd menu menuitem, {bar} .csd menu menuitem" for bar in f.bars)
    return f"""/* the panel's popup menus (the clock, sound, the tray, an applet's or a
   plugin's right-click menu) at Menu roundness, as Cinnamon's applet menus
   (xl_cheese): they're GTK menus, which take Global's. A popup that isn't a
   menu (XFCE's calendar) is a plain window, square whatever the theme. */
{menus} {{
  border-radius: {r}px; }}
{menu_items(t, menus, items)}{both(".background.csd.popup")} {{
  border-radius: {r}px; }}
{",\n".join(f"{bar}.csd.popup decoration, {bar} window.csd.popup decoration" for bar in f.bars)} {{
  border-radius: {r}px; }}
{_menu_colors(t, [s for bar in f.bars for s in (f"{bar} menu", f"{bar}.popup menu")],
              [s for bar in f.bars for s in (f"{bar} menu menuitem", f"{bar}.popup menu menuitem")], style)}"""


def whisker_css(t: dict[str, str]) -> str:
    """XFCE's Whisker menu, from the menu tokens, as Cinnamon's main menu."""
    m = "#whiskermenu-window"
    return f"""/* XFCE's Whisker menu: Cinnamon's menu colours, roundness and hovers. Its
   opacity is Whisker's own setting, which Apply sets to Menu opacity: the
   menu has see-through corners only below 100% (cli.whisker_opacity) */
{m} {{
  color: {t["menu.text"]};
  background-color: {t["menu.menu_bg"]};
  border: none;
  border-radius: {t["menu.r2"]}px; }}
/* the edge: Whisker paints only the window's background, and its contents sit
   in a frame whose border stayed square round a rounded menu (xl_cheese) */
{m} > frame > border {{
  border: 1px solid {t["menu.border"]};
  border-radius: {t["menu.r2"]}px; }}
{m} .launchers, {m} scrolledwindow, {m} viewport,
{m} treeview.view, {m} iconview {{
  background-color: transparent; }}
/* the app list: on the view colour, as Mint-Y's (lighter than the menu on
   light themes), so its hover reads better than on the menu's own colour
   (xl_cheese); the categories stay on the menu's. Whisker makes only the
   window's background see-through, so the list takes Menu opacity itself */
{m} .launchers-pane {{
  background-color: rgba({t["menu.base_rgb"]}, {t["menu.opacity"]}); }}
{m} entry {{
  border-radius: {t["menu.r"]}px; }}
{m} .category-button, {m} .command-button {{
  color: {t["menu.text"]};
  border: 1px solid transparent;
  border-radius: {t["menu.item_r"]}px;
  background-color: transparent;
  background-image: none;
  box-shadow: none;
  transition-duration: {t["hover_out_ms"]}ms; }}
{m} .category-button:hover, {m} .command-button:hover,
{m} treeview.view:hover, {m} treeview.view:selected, {m} iconview:hover, {m} iconview:selected {{
  color: {t["menu.main_hover_fg"]};
  background-color: {t["menu.main_hover"]};
  background-image: linear-gradient(to bottom, {t["menu.main_hover_top"]}, {t["menu.main_hover_bottom"]});
  box-shadow: {t["menu.main_hover_ring"]};
  transition-duration: {t["hover_in_ms"]}ms; }}
{m} .category-button:checked, {m} .category-button:checked:hover {{
  color: {t["menu.category_fg"]};
  background-color: {t["menu.category"]};
  background-image: linear-gradient(to bottom, {t["menu.category_top"]}, {t["menu.category_bottom"]});
  box-shadow: {t["menu.category_ring"]}; }}
{m} .category-button:checked label {{ color: {t["menu.category_fg"]}; }}
{m} treeview.view {{
  border-radius: {t["menu.item_r"]}px; }}
"""
