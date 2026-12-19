"""Window borders: the parts of metacity-1/metacity-theme-3.xml that need logic.

Muffin draws traditional title bars from metacity-theme-3.xml. Most of the
file is a template (templates/metacity-1/metacity-theme-3.xml.tmpl); this
module adds what a template can't express, since its drawing language has no
conditionals:

    geometry   corner radius and side widths (button geometry and drawing
               come from cheeselooks/titlebuttons.py)
    borders    0-6 px borders: filled bands on each side, and the rounded
               top corners pixel by pixel on Marco's mask (nothing at all at
               width 0)

The title bar, title text and buttons use the same tokens as GTK headerbars,
so both kinds of window match.
"""

from __future__ import annotations

import math

from . import palette as pal


def _band(x: str, y: str, w: str, h: str, color: str) -> str:
    return f'<rectangle color="{color}" x="{x}" y="{y}" width="{w}" height="{h}" filled="true"/>'


def marco_cut(radius: int, y: int) -> int:
    """How many pixels of row y Marco leaves out at a rounded top corner. Its
    window shape is a 1-bit mask, rounded at radius + sqrt(radius) over the
    top `radius` rows (marco src/ui/frames.c, get_visible_region)."""
    if y >= radius:
        return 0
    big = math.sqrt(radius) + radius
    return math.floor(0.5 + big - math.sqrt(big * big - (big - (y + 0.5)) ** 2))


def _corner_px(radius: int, width: int, color: str) -> list[str]:
    """Both rounded top corners, pixel by pixel on Marco's own mask: the
    border runs unbroken along the edge Marco keeps, and its inner edge is
    soft (xl_cheese: smooth arcs lost their outer pixels to the mask, and the
    border thinned out round the corner)."""
    from .xfwm import _Round, _runs
    rnd = _Round(radius, width, inside=lambda x, y: x >= marco_cut(radius, y))
    out = []
    for y in range(rnd.n):
        row = [rnd.pixel(x, y)[1] if rnd.pixel(x, y)[0] else 0.0 for x in range(rnd.n)]
        for x0, x1, a in _runs(row):
            if not a:
                continue
            for x in (str(x0), f"width-{x1}"):
                if a >= 1:
                    out.append(f'<rectangle color="{color}" x="{x}" y="{y}" width="{x1 - x0}" height="1" filled="true"/>')
                else:
                    out.append(f'<tint color="{color}" alpha="{a:g}" x="{x}" y="{y}" width="{x1 - x0}" height="1"/>')
    return out


def border_ops(color: str, width: int, radius: int, sides: str = "tlrb") -> str:
    """Draw ops for a border `width` px wide on the given sides (t, l, r, b).
    The top corners are rounded by `radius` when both top and side are drawn."""
    if width <= 0:
        return "<!-- no border -->"
    w = str(width)
    rr = radius if ("t" in sides and radius > 0) else 0
    ops = []
    if "t" in sides:
        ops.append(_band(str(rr), "0", f"width-{2 * rr}", w, color))
    if "l" in sides:
        ops.append(_band("0", str(rr), w, f"height-{rr}", color))
    if "r" in sides:
        ops.append(_band(f"width-{w}", str(rr), w, f"height-{rr}", color))
    if "b" in sides:
        ops.append(_band("0", f"height-{w}", "width", w, color))
    if rr:
        ops += _corner_px(rr, width, color)
    return "\n\t".join(ops)


def tokens(t: dict[str, str]) -> dict[str, str]:
    """Window-border tokens for the metacity template (needs the wb.*, r and r2 tokens)."""
    bw, radius = int(t["wb.border_width"]), int(t["wb.r"])
    unfocused_border = pal.mix(t["wb.border"], t["wb.unfocused"], 0.3)
    out = {
        "wb.radius": str(radius),
        "wb.side": str(bw),
        "wb.border_unfocused": unfocused_border,
    }
    for name, color in (("focused", t["wb.border"]), ("unfocused", unfocused_border)):
        out[f"wb.ops.border_{name}"] = border_ops(color, bw, radius)
        out[f"wb.ops.border_left_{name}"] = border_ops(color, bw, 0, "l")      # tiled right
        out[f"wb.ops.border_right_{name}"] = border_ops(color, bw, 0, "r")     # tiled left
    return out
