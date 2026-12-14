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

from . import palette as pal, panelmarker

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


def css(t: dict[str, str], style) -> str:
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

    return f"""/* MATE's panel: its colour, opacity and gradient, and the style's panel
   buttons (cheeselooks/matepanel.py) */
{BAR} {{
  color: {t["panel.text"]};
  background-color: {pal.rgba(t["panel.panel"], op)};
  background-image: {_stops(t["panel.panel_top"], t["panel.panel_bottom"], bar_shape, style, panel, op)}; }}
/* applets that run on their own (the window list, show desktop, the tray…)
   are windows embedded in the panel with the panel's classes, so they paint
   the bar themselves, and painted both its see-through colour and its
   see-through gradient over it: a more opaque band (xl_cheese). The gradient
   alone is the bar, once. */
#PanelPlug {{
  background-color: transparent; }}
{_sel("menubar")} {{
  background-color: transparent;
  background-image: none; }}
{_sel("menubar", "#PanelApplet label", "#PanelApplet image", "label")} {{
  color: {t["panel.text"]}; }}
{_sel("menubar > menuitem:hover")} {{
  color: {t[w + "hover_fg"]};
  background-image: {face("hover")};
  border-radius: {t["panel.r"]}px; }}

/* window list: every button is a window, raised as the style draws them.
   The gap: libwnck places its buttons itself and ignores CSS margins
   (tested on a real mate-panel), so each side has a transparent border of
   half the gap, the background stops inside it, and the visible 1px
   border is an inset shadow. The corners are widened by the same amount so
   the drawn shape keeps the panel's roundness. */
{_sel("#tasklist-button")} {{
  color: {t[w + "color_fg"]};
  font-weight: {t["panel.label_weight"]};
  padding: 0 {pad}px;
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
{_sel("#tasklist-button:hover")} {{
  color: {t[w + "hover_fg"]};
  border-color: transparent;
  background-color: {t[w + "hover_color"]};
  background-image: {face("hover")};
  box-shadow: {shadows(t[w + "hover_border"], t[w + "hover_shadow"])};
  transition-duration: {t["hover_in_ms"]}ms; }}
{_sel("#tasklist-button:checked", "#tasklist-button:active", "#tasklist-button:checked:hover")} {{
  color: {t[w + "selected_fg"]};
  font-weight: {t["panel.label_weight_focus"]};
  border-color: transparent;
  background-color: {t[w + "selected_color"]};
  background-image: {face("selected")};
  box-shadow: {shadows(t[w + "selected_border"], t[w + "shadow"], marker=True)}; }}
{_sel("#tasklist-button label", "#tasklist-button image",
       "#tasklist-button:checked label", "#tasklist-button:active label")} {{
  color: inherit; }}

/* launchers, the menu button and applets (the clock): flat until hovered; the
   border is always 1px (the base theme's hover has "border: none", which made
   the clock 2px smaller on hover and the panel shift, xl_cheese) */
{_sel("button:not(#tasklist-button)")} {{
  color: {t["panel.text"]};
  border: 1px solid transparent;
  border-radius: {t["panel.r"]}px;
  background-color: transparent;
  background-image: none;
  box-shadow: none; }}
{_sel("button:not(#tasklist-button):hover")} {{
  color: {t[w + "hover_fg"]};
  border: 1px solid {t[w + "hover_border"]};
  background-color: {t[w + "hover_color"]};
  background-image: {face("hover")};
  box-shadow: {t[w + "hover_shadow"]}; }}
{_sel("button:not(#tasklist-button):checked", "button:not(#tasklist-button):active")} {{
  color: {t[w + "selected_fg"]};
  border: 1px solid {t[w + "selected_border"]};
  background-color: {t[w + "selected_color"]};
  background-image: {face("selected")};
  box-shadow: {t[w + "pressed_shadow"]}; }}
"""


def menu_css(t: dict[str, str]) -> str:
    """Mint's menu on MATE, from the menu tokens (built after the panel's)."""
    return f"""/* Mint's menu on MATE (mintmenu): its window is named mintmenu, its
   entries are plain buttons; Menu-item roundness as on Cinnamon's menu. The
   menu's own roundness and opacity can't come from a theme there: mintmenu's
   window has no see-through (RGBA) visual, so corners and opacity would
   paint solid. */
#mintmenu button {{
  border-radius: {t["menu.item_r"]}px; }}
"""
