"""XFCE's window borders: an xfwm4 theme drawn from the theme's colours.

An xfwm4 theme is a `themerc` and a set of pictures: the title bar in five
parts (title-1 … title-5), the two top corners, the sides, the bottom and its
corners, and every window button in every state, each for focused (active)
and unfocused (inactive) windows. xfwm4 looks for each picture as SVG first,
so all of them are written here as SVG text, worked out from the same tokens
as the GTK header bars and Muffin's title bars: the title bar's colours and
gradient shape, Window roundness, Border width, the window button style.

How xfwm4 puts them together (xfwm4 src/frame.c):

    title bar height   the height of title-3
    border widths      the widths of left / right, the height of bottom
    top corners        drawn at the frame's top corners, the title bar's
                       height; see-through outside the rounded corner
    title-1 … title-5  tiled across between the corners, under the buttons;
                       all five the same here, so the bar is one piece
    buttons            small windows of their own over the title bar, each
                       painted with its picture: so the picture carries the
                       bar's own background behind the button (a see-through
                       part would be a hole in the frame, not the bar)

A button's picture is the button's click area (titlebuttons.geometry), set
where xfwm4 puts it: centred in the title bar's height.
"""

from __future__ import annotations

from pathlib import Path

from . import titlebuttons as tb

TILE = 8              # width of the tiled title parts, height of the tiled sides
ICONS = Path(__file__).resolve().parent.parent / "templates" / "metacity-1"

# xfwm4's buttons -> (our function, toggled function)
BUTTONS = {"menu": ("menu", "menu"), "stick": ("stick", "unstick"), "shade": ("shade", "unshade"),
           "hide": ("minimize", "minimize"), "maximize": ("maximize", "unmaximize"),
           "close": ("close", "close")}
# xfwm4's states -> (our face state, focused bar behind it)
STATES = {"active": ("rest", True), "inactive": ("backdrop", False),
          "prelight": ("hover", True), "pressed": ("pressed", True)}


def _svg(w: int, h: int, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{body}</svg>\n')


def _stops(t: dict[str, str]) -> list[tuple[str, str]]:
    return [tuple(s.split(":", 1)) for s in t["wb.title_stops"].split()]


class _Bar:
    """The title bar's background for focused or unfocused windows, drawable
    at any width and from any height down (a button's picture starts lower)."""

    def __init__(self, t: dict[str, str], focused: bool):
        self.h, self.bw = int(t["wb.height"]), int(t["wb.border_width"])
        self.border = t["wb.border"] if focused else t["wb.border_unfocused"]
        self.hl = float(t.get("wb.highlight_alpha", "0"))
        if focused:
            stops = _stops(t)
            self.fill_def = ('<linearGradient id="bar" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
                             f'x2="0" y2="{self.h}">'
                             + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
                             + "</linearGradient>")
            self.fill = "url(#bar)"
        else:
            self.fill_def, self.fill = "", t["wb.unfocused"]

    def defs(self) -> str:
        return f"<defs>{self.fill_def}</defs>" if self.fill_def else ""

    def band(self, x0: float, w: float) -> str:
        """The bar from x0, w wide: the colour, the light line under the top
        border, the top border (the frame's own border runs along the top)."""
        out = f'<rect x="{x0:g}" y="0" width="{w:g}" height="{self.h}" fill="{self.fill}"/>'
        if self.hl > 0:
            out += (f'<rect x="{x0:g}" y="{self.bw}" width="{w:g}" height="1" '
                    f'fill="#FFFFFF" fill-opacity="{self.hl:g}"/>')
        if self.bw:
            out += f'<rect x="{x0:g}" y="0" width="{w:g}" height="{self.bw}" fill="{self.border}"/>'
        return out


def _corner(bar: _Bar, r: int, right: bool) -> tuple[int, str]:
    """A top corner: as wide as the rounding (at least the border), the bar's
    height; the border follows the curve, outside it is see-through."""
    h, bw = bar.h, bar.bw
    w = max(r, bw, 1)
    ri = max(r - bw, 0)

    def shape(x: float, top: float, rad: float) -> str:
        if rad <= 0:
            return f"M{x:g} {h}V{top:g}H{w}V{h}Z"
        return f"M{x:g} {h}V{top + rad:g}A{rad:g} {rad:g} 0 0 1 {x + rad:g} {top:g}H{w}V{h}Z"

    body = f'<clipPath id="in"><path d="{shape(bw, bw, ri)}"/></clipPath>'
    if bw:
        body += f'<path d="{shape(0, 0, r)}" fill="{bar.border}"/>'
    # the bar inside the border, clipped to the inner curve
    inner = (f'<rect x="0" y="0" width="{w}" height="{h}" fill="{bar.fill}"/>'
             + (f'<rect x="0" y="{bw}" width="{w}" height="1" fill="#FFFFFF" fill-opacity="{bar.hl:g}"/>'
                if bar.hl > 0 else ""))
    body += f'<g clip-path="url(#in)">{inner}</g>'
    if right:
        body = f'<g transform="translate({w} 0) scale(-1 1)">{body}</g>'
    return w, _svg(w, h, bar.defs() + body)


def _nested(svg: str, x: float, y: float) -> str:
    """Another SVG drawn at (x, y) inside this one."""
    import re
    svg = svg[svg.index("<svg"):]        # no XML declaration or comments before it
    return re.sub(r"<svg\s", f'<svg x="{x:g}" y="{y:g}" ', svg, count=1)


def _glyph(t: dict[str, str], style: str, fn: str, color: str, size: int, grow: float) -> str:
    """The glyph for a function: the style's set (or the icon theme's), else
    Mint's picture for it in metacity-1, recoloured."""
    glyphs = tb._glyphs(t, style)
    if fn in glyphs:
        return tb.glyph_svg(tb.grown(glyphs[fn], grow), color, size)
    if not glyphs:      # the icon theme's
        svg = tb.icon_theme_glyph(fn, color)
        if svg:
            return svg
        if fn in tb.GLYPH_SETS["regular"]:
            return tb.glyph_svg(tb.GLYPH_SETS["regular"][fn], color, size)
    c, a = tb._split_color(color)
    src = (ICONS / f"{tb.METACITY_ICONS[fn]}-icon.svg")
    if not src.exists():
        src = ICONS / f"{tb.METACITY_ICONS[fn.removeprefix('un')]}-icon.svg"
    svg = src.read_text(encoding="utf-8").replace("#808080", c)
    if a < 1:
        svg = svg.replace("<svg", f'<svg opacity="{a:g}"', 1)
    return svg


def _sized(svg: str, size: int) -> str:
    """An SVG drawn at size x size, its own drawing scaled to fit (a viewBox
    from its width and height when it has none)."""
    import re
    svg = svg[svg.index("<svg"):]
    j = svg.index(">")
    head, rest = svg[:j], svg[j + 1:]
    if "viewBox" not in head:
        m_w = re.search(r'\swidth="([\d.]+)', head)
        m_h = re.search(r'\sheight="([\d.]+)', head)
        if m_w and m_h:
            head += f' viewBox="0 0 {m_w.group(1)} {m_h.group(1)}"'
    head = re.sub(r'\s(width|height)="[^"]*"', "", head)
    return f'{head} width="{size}" height="{size}">{rest}'


def _buttons(t: dict[str, str], bars: dict[bool, _Bar]) -> dict[str, str]:
    style = t["wb.button_style"]
    g = tb.geometry(style, t)
    fc = tb.faces(style, t)
    shape = tb._shape(t)
    h_bar = bars[True].h
    oy = (h_bar - g.h + 1) // 2           # where xfwm4 puts it: centred in the bar
    size = g.glyph or 16
    files = {}
    for xb, (fn, toggled_fn) in BUTTONS.items():
        for toggled in (False, True):
            f = toggled_fn if toggled else fn
            kind = tb._kind(f)
            for xs, (state, focused) in STATES.items():
                bar = bars[focused]
                face = fc[(kind, state)]
                body = f'<g transform="translate(0 {-oy})">{bar.band(0, g.w)}</g>'
                if face.shape != "none":
                    body += _nested(tb.face_svg(face, g.fw, g.fh, (None, 0), shape),
                                    (g.w - g.fw) / 2, (g.h - g.fh) / 2)
                if face.glyph is not None:
                    s = round(size * face.grow) if not tb._glyphs(t, style) else size
                    glyph = _sized(_glyph(t, style, f, face.glyph, s, face.grow), s)
                    body += _nested(glyph, (g.w - s) / 2, (g.h - s) / 2)
                name = f"{xb}-{'toggled-' if toggled else ''}{xs}"
                files[name] = _svg(g.w, g.h, bar.defs() + body)
    return files


def themerc(t: dict[str, str]) -> str:
    g = tb.geometry(t["wb.button_style"], t)
    return "\n".join((
        "# xfwm4 theme generated by Theme Roller from your colours (cheeselooks/xfwm.py)",
        f"active_text_color={t['wb.text']}",
        f"inactive_text_color={t['wb.unfocused_text']}",
        "title_alignment=center",
        "full_width_title=true",
        "title_shadow_active=false",
        "title_shadow_inactive=false",
        "title_vertical_offset_active=0",
        "title_vertical_offset_inactive=0",
        f"button_offset={g.edge}",
        f"button_spacing={g.gap}",
        "maximized_offset=0",
        "",
    ))


def files(t: dict[str, str]) -> dict[str, str]:
    """{picture name (no extension) or 'themerc': its text}."""
    bars = {True: _Bar(t, True), False: _Bar(t, False)}
    r, bw = int(t["wb.r"]), int(t["wb.border_width"])
    out = {"themerc": themerc(t)}
    for focused, state in ((True, "active"), (False, "inactive")):
        bar = bars[focused]
        for n in range(1, 6):
            out[f"title-{n}-{state}"] = _svg(TILE, bar.h, bar.defs() + bar.band(0, TILE))
        for right, name in ((False, "top-left"), (True, "top-right")):
            _w, svg = _corner(bar, r, right)
            out[f"{name}-{state}"] = svg
        if bw:     # none at all for Border width 0: xfwm4 then draws no sides
            fill = f'fill="{bar.border}"'
            out[f"left-{state}"] = _svg(bw, TILE, f'<rect width="{bw}" height="{TILE}" {fill}/>')
            out[f"right-{state}"] = out[f"left-{state}"]
            out[f"bottom-{state}"] = _svg(TILE, bw, f'<rect width="{TILE}" height="{bw}" {fill}/>')
            out[f"bottom-left-{state}"] = _svg(bw, bw, f'<rect width="{bw}" height="{bw}" {fill}/>')
            out[f"bottom-right-{state}"] = out[f"bottom-left-{state}"]
    out.update(_buttons(t, bars))
    return out


def tokens(t: dict[str, str]) -> dict[str, str]:
    """The xfwm4 theme as "file:xfwm4/<name>" tokens (written at install)."""
    return {f"file:xfwm4/{name}" + ("" if name == "themerc" else ".svg"): text
            for name, text in files(t).items()}
