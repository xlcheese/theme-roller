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


def _stops(t: dict[str, str], key: str = "wb.title_stops") -> list[tuple[str, str]]:
    return [tuple(s.split(":", 1)) for s in t[key].split()]


class _Bar:
    """The title bar's background for focused or unfocused windows, drawable
    at any width and from any height down (a button's picture starts lower)."""

    def __init__(self, t: dict[str, str], focused: bool):
        self.h, self.bw = int(t["wb.height"]), int(t["wb.border_width"])
        self.border = t["wb.border"] if focused else t["wb.border_unfocused"]
        self.hl = float(t.get("wb.highlight_alpha", "0"))
        self.line = t.get("wb.bottom_line" if focused else "wb.bottom_line_unfocused", "")
        # unfocused: the same gradient faded by Unfocused depth, ending on the same colour
        stops = _stops(t, "wb.title_stops" if focused else "wb.unfocused_stops")
        if len({c for _o, c in stops}) > 1:
            self.fill_def = ('<linearGradient id="bar" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
                             f'x2="0" y2="{self.h}">'
                             + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
                             + "</linearGradient>")
            self.fill = "url(#bar)"
        else:
            self.fill_def, self.fill = "", stops[-1][1]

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
        if self.line:      # [title_bar] bottom_line
            out += f'<rect x="{x0:g}" y="{self.h - 1}" width="{w:g}" height="1" fill="{self.line}"/>'
        return out


class _Round:
    """The window's top corner, pixel by pixel. xfwm4 keeps a picture's pixel
    only where it is fully opaque (anything less is a hole: its window shape is
    a 1-bit mask), so the curve's outside edge can't be soft. It is drawn here
    as the closest staircase (a pixel is in when at least half of it is
    inside the curve), the border runs unbroken along it, and the border's
    inner edge, inside the window, is smooth.

    Coordinates are frame pixels from the corner: x from the window's side,
    y from its top; the right corner is the mirror image."""

    SAMPLES = 4

    def __init__(self, r: int, bw: int, inside=None):
        """inside: (x, y) -> drawn, for a window manager whose own mask is
        known (Marco's, metacity.py); else a pixel at least half inside."""
        self.r, self.bw = max(r, 0), bw
        self.n = max(self.r, bw)
        n = self.n
        self.inside = [[inside(x, y) if inside else self._cover(x, y, self.r, 0) >= 0.5 for x in range(n)]
                       for y in range(n)]
        # steps from the outside (past the top and the side too), for the border
        far = 10 ** 6
        dist = [[far] * n for _ in range(n)]
        todo = []
        for y in range(n):
            for x in range(n):
                if not self.inside[y][x]:
                    dist[y][x] = 0
                elif x == 0 or y == 0:
                    dist[y][x] = 1
                else:
                    continue
                todo.append((x, y))
        while todo:
            nxt = []
            for x, y in todo:
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < n and 0 <= ny < n and dist[ny][nx] > dist[y][x] + 1:
                        dist[ny][nx] = dist[y][x] + 1
                        nxt.append((nx, ny))
            todo = nxt
        self.weight = [[0.0] * n for _ in range(n)]
        for y in range(n):
            for x in range(n):
                if not self.inside[y][x] or not bw:
                    continue
                if dist[y][x] <= bw:
                    self.weight[y][x] = 1.0
                else:
                    self.weight[y][x] = round(1 - self._cover(x, y, self.r - bw, bw), 2)

    def _cover(self, x: int, y: int, rad: float, inset: int) -> float:
        """How much of pixel (x, y) is inside the rounded rectangle set in by
        inset with its corner rounded to rad (its centre at (r, r))."""
        k, hit = self.SAMPLES, 0
        for i in range(k):
            for j in range(k):
                px, py = x + (i + 0.5) / k, y + (j + 0.5) / k
                if px < inset or py < inset:
                    continue
                if px < self.r and py < self.r and rad > 0:
                    hit += (px - self.r) ** 2 + (py - self.r) ** 2 <= rad * rad
                elif px < self.r and py < self.r:
                    hit += rad >= 0 and (px >= inset and py >= inset)
                else:
                    hit += 1
        return hit / (k * k)

    def pixel(self, x: int, y: int) -> tuple[bool, float]:
        """(drawn at all, how much of it is border)."""
        if x < self.n and y < self.n:
            return self.inside[y][x], self.weight[y][x]
        return True, 1.0 if (x < self.bw or y < self.bw) else 0.0


def _runs(values: list) -> list[tuple[int, int, object]]:
    """[(start, end, value)] for each run of equal values in a row."""
    out, start = [], 0
    for i in range(1, len(values) + 1):
        if i == len(values) or values[i] != values[start]:
            out.append((start, i, values[start]))
            start = i
    return out


def _corner(bar: _Bar, rnd: _Round, right: bool) -> tuple[int, str]:
    """A top corner: as wide as the rounding (at least the border), the bar's
    height; the bar, its light line, and the border along the curve."""
    h, bw = bar.h, bar.bw
    w = max(rnd.r, bw, 1)
    body = []
    for y in range(h):
        px = [rnd.pixel(x, y) for x in range(w)]
        for x0, x1, inside in _runs([p[0] for p in px]):
            if inside:
                fill = bar.line if (bar.line and y == h - 1) else bar.fill
                body.append(f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="1" fill="{fill}"/>')
        if y == bw and bar.hl > 0:
            for x0, x1, a in _runs([0.0 if not p[0] else round(bar.hl * (1 - p[1]), 3) for p in px]):
                if a:
                    body.append(f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="1" '
                                f'fill="#FFFFFF" fill-opacity="{a:g}"/>')
        for x0, x1, a in _runs([p[1] if p[0] else 0.0 for p in px]):
            if a:
                body.append(f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="1" fill="{bar.border}"'
                            + (f' fill-opacity="{a:g}"' if a < 1 else "") + "/>")
    body = "".join(body)
    if right:
        body = f'<g transform="translate({w} 0) scale(-1 1)">{body}</g>'
    return w, _svg(w, h, bar.defs() + f'<g shape-rendering="crispEdges">{body}</g>')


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


# Window Borders' button side -> xfwm4's button_layout, which Apply writes
# (cli._button_layout): the same buttons as GTK and Muffin (H minimize,
# M maximize, C close, | the title; xfwm4 also has O menu, S shade, T stick)
XFWM_LAYOUTS = {"right": "|HMC", "left": "CHM|"}
LETTERS = {"O": "menu", "T": "stick", "S": "shade", "H": "hide", "M": "maximize", "C": "close"}


def button_layout(t: dict[str, str]) -> str:
    return XFWM_LAYOUTS["left" if not t["wb.button_layout"].startswith(":") else "right"]


def gap(t: dict[str, str]) -> int:
    """Space between buttons: the style's own and Button spacing, as GTK has."""
    style = t["wb.button_style"]
    return tb.geometry(style, t).gap + tb.spacing(style, t)


def _joins(t: dict[str, str]) -> dict[str, str]:
    """Linked: each side's buttons are one group (first / middle / last / only)."""
    out = {}
    for side in button_layout(t).split("|"):
        names = [LETTERS[c] for c in side]
        for i, b in enumerate(names):
            out[b] = ("only" if len(names) == 1 else "first" if i == 0
                      else "last" if i == len(names) - 1 else "middle")
    return out


def _reach(shadow: str) -> tuple[float, float, float, float]:
    """How far a box-shadow's outer layers reach past the face: left, right, top, bottom."""
    out = [0.0] * 4
    for inset, x, y, b, sp, _c in tb._shadow_layers(shadow):
        if not inset:
            for i, v in enumerate((sp + b - x, sp + b + x, sp + b - y, sp + b + y)):
                out[i] = max(out[i], v)
    return tuple(out)


class _Layout:
    """Where xfwm4 puts each button, and how large its picture is.

    A button's picture is its click area, plus room for the face's recess and
    drop shadow where they reach past it (GTK draws them into the space round
    the button; xfwm4 can only show what's in the picture): into the space
    between buttons (button_spacing is cut by as much), at the outer ends into
    the space to the frame edge (button_offset), and up and down within the bar."""

    def __init__(self, t: dict[str, str], g, fc: dict, bar_h: int):
        style = t["wb.button_style"]
        self.g, self.style = g, style
        self.bw = int(t["wb.border_width"])
        self.joins = _joins(t)
        self.oy = (bar_h - g.h + 1) // 2           # where xfwm4 puts it: centred in the bar
        mx, my = (g.w - g.fw) // 2, (g.h - g.fh) // 2
        side_need, v_need = 0.0, 0.0
        for xb, (fn, toggled_fn) in BUTTONS.items():
            for f in (fn, toggled_fn):
                for state, _focused in STATES.values():
                    l, r, top, bottom = _reach(self.shadow(fc[(tb._kind(f), state)], xb))
                    side_need = max(side_need, l - mx, r - mx)
                    v_need = max(v_need, top - my, bottom - my)
        need = int(side_need + 0.999)
        self.gap = gap(t)
        self.e_join = max(0, min(need, self.gap // 2))
        self.e_end = max(0, min(need, g.edge))
        room = min(self.oy - self.bw, bar_h - self.oy - g.h)
        self.e_v = max(0, min(int(v_need + 0.999), room))
        self.offset = g.edge - self.e_end
        self.spacing = self.gap - 2 * self.e_join
        left, right = button_layout(t).split("|")
        self.sides = {}            # xfwm4 button -> (left room, right room)
        self.places = {}           # xfwm4 button -> (on the right, frame px from that side to the picture)
        for chars, on_right in ((left, False), (right[::-1], True)):
            u = self.bw + self.offset
            for i, ch in enumerate(chars):
                b = LETTERS[ch]
                outer = self.e_end if i == 0 else self.e_join
                inner = self.e_end if i == len(chars) - 1 else self.e_join     # beside the title: free
                self.sides[b] = (inner, outer) if on_right else (outer, inner)
                self.places[b] = (on_right, u)
                u += g.w + sum(self.sides[b]) + self.spacing

    def shadow(self, face, xb: str) -> str:
        if face.shape != "rect":
            return "none"
        if self.style == "linked":
            # the group's recess as strips, its drop shadow under each piece
            return tb._group_shadow(face.shadow3, self.joins.get(xb, "only"), lean=(0, 0))
        return face.shadow3

    def size(self, xb: str) -> tuple[int, int, int, int]:
        """(picture width, height, the click area's x and y in it)."""
        l, r = self.sides.get(xb, (self.e_join, self.e_join))
        return self.g.w + l + r, self.g.h + 2 * self.e_v, l, self.e_v


def _cut(rnd: _Round, place: tuple[bool, int] | None, w: int, h: int, oy: int) -> str:
    """A clip path leaving out the pixels of a button's picture that fall on
    the window's border or outside its rounded corner: see-through there, so
    the corner and the bar under the button show (xfwm4 shapes every button
    by its picture). Maximized, the corners are hidden and the plain bar shows."""
    if place is None:
        return ""
    right, u0 = place
    holes = []
    for j in range(h):
        row = []
        for i in range(w):
            u = u0 + (w - 1 - i if right else i)
            inside, weight = rnd.pixel(u, oy + j)
            row.append(not inside or weight > 0)
        holes += [f"M{x0} {j}h{x1 - x0}v1h{x0 - x1}Z" for x0, x1, v in _runs(row) if v]
    if not holes:
        return ""
    return (f'<clipPath id="cut"><path clip-rule="evenodd" shape-rendering="crispEdges" '
            f'd="M0 0H{w}V{h}H0Z{"".join(holes)}"/></clipPath>')


def _buttons(t: dict[str, str], bars: dict[bool, _Bar], rnd: _Round) -> dict[str, str]:
    style = t["wb.button_style"]
    g = tb.geometry(style, t)
    fc = tb.faces(style, t)
    shape = tb._shape(t)
    lay = _Layout(t, g, fc, bars[True].h)
    size = g.glyph or 16
    files = {}
    for xb, (fn, toggled_fn) in BUTTONS.items():
        place = lay.places.get(xb)
        pw, ph, cx, cy = lay.size(xb)
        top = lay.oy - cy                          # the picture's top in the bar
        cut = _cut(rnd, place, pw, ph, top)
        # gargantuan buttons fill the bar: the outer one's corner follows the window's
        corner = ((("right" if place[0] else "left"), max(0, rnd.r - rnd.bw))
                  if style == "gargantuan" and place and place[1] == rnd.bw + lay.offset else (None, 0))
        joined = lay.joins.get(xb, "only") if style == "linked" else None
        for toggled in (False, True):
            f = toggled_fn if toggled else fn
            kind = tb._kind(f)
            for xs, (state, focused) in STATES.items():
                bar = bars[focused]
                face = fc[(kind, state)]
                body = f'<g transform="translate(0 {-top})">{bar.band(0, pw)}</g>'
                fx, fy = cx + (g.w - g.fw) // 2, cy + (g.h - g.fh) // 2
                if face.shape != "none":
                    if corner[0] or face.shape != "rect":
                        body += _nested(tb.face_svg(face, g.fw, g.fh, corner, shape, joined), fx, fy)
                    else:     # its highlight, shade, recess and drop shadow, as GTK draws them
                        svg, pad = tb.shadowed_face_svg(face, g.fw, g.fh, lay.shadow(face, xb), shape, joined)
                        body += _nested(svg, fx - pad, fy - pad)
                if face.glyph is not None:
                    s = round(size * face.grow) if not tb._glyphs(t, style) else size
                    glyph = _sized(_glyph(t, style, f, face.glyph, s, face.grow), s)
                    # on whole pixels: half a pixel blurs every straight line
                    body += _nested(glyph, cx + (g.w - s) // 2, cy + (g.h - s) // 2)
                if cut:
                    body = f'{cut}<g clip-path="url(#cut)">{body}</g>'
                name = f"{xb}-{'toggled-' if toggled else ''}{xs}"
                files[name] = _svg(pw, ph, bar.defs() + body)
    return files


def themerc(t: dict[str, str]) -> str:
    style = t["wb.button_style"]
    g = tb.geometry(style, t)
    lay = _Layout(t, g, tb.faces(style, t), int(t["wb.height"]))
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
        f"button_offset={lay.offset}",
        f"button_spacing={lay.spacing}",
        # maximized, as Muffin and Marco: the buttons as far from the screen's
        # edge as from a window's, and no border along the top (xfwm4 moves
        # the title bar up by this much, past the screen's top)
        f"maximized_offset={lay.offset}",
        f"frame_border_top={lay.bw}",
        "",
    ))


def files(t: dict[str, str]) -> dict[str, str]:
    """{picture name (no extension) or 'themerc': its text}."""
    bars = {True: _Bar(t, True), False: _Bar(t, False)}
    r, bw = int(t["wb.r"]), int(t["wb.border_width"])
    rnd = _Round(r, bw)
    out = {"themerc": themerc(t)}
    for focused, state in ((True, "active"), (False, "inactive")):
        bar = bars[focused]
        for n in range(1, 6):
            out[f"title-{n}-{state}"] = _svg(TILE, bar.h, bar.defs() + bar.band(0, TILE))
        for right, name in ((False, "top-left"), (True, "top-right")):
            _w, svg = _corner(bar, rnd, right)
            out[f"{name}-{state}"] = svg
        if bw:     # none at all for Border width 0: xfwm4 then draws no sides
            fill = f'fill="{bar.border}"'
            out[f"left-{state}"] = _svg(bw, TILE, f'<rect width="{bw}" height="{TILE}" {fill}/>')
            out[f"right-{state}"] = out[f"left-{state}"]
            out[f"bottom-{state}"] = _svg(TILE, bw, f'<rect width="{TILE}" height="{bw}" {fill}/>')
            out[f"bottom-left-{state}"] = _svg(bw, bw, f'<rect width="{bw}" height="{bw}" {fill}/>')
            out[f"bottom-right-{state}"] = out[f"bottom-left-{state}"]
    out.update(_buttons(t, bars, rnd))
    return out


def tokens(t: dict[str, str]) -> dict[str, str]:
    """The xfwm4 theme as "file:xfwm4/<name>" tokens (written at install)."""
    out = {f"file:xfwm4/{name}" + ("" if name == "themerc" else ".svg"): text
           for name, text in files(t).items()}
    out["xfwm.button_layout"] = button_layout(t)
    return out
