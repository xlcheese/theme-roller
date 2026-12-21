"""Color math and palette derivation.

Every color in the theme is worked out here from three picks: accent,
background and text. The rules match docs/dev/design-spec.md, section 3.
"""

from __future__ import annotations

import re

WHITE = "#FFFFFF"
BLACK = "#000000"
ATTENTION_RED = "#E5534B"
DESTRUCTIVE = "#F04A50"   # Mint-Y's destructive-action red; semantic, so fixed

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def is_hex(value: object) -> bool:
    return isinstance(value, str) and bool(_HEX_RE.match(value.strip()))


def normalize(value: str) -> str:
    """Return a color as uppercase #RRGGBB. Accepts #RGB, RGB, #RRGGBB, RRGGBB."""
    m = _HEX_RE.match(value.strip())
    if not m:
        raise ValueError(f"not a hex color: {value!r}")
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return "#" + h.upper()


def to_rgb(color: str) -> tuple[int, int, int]:
    h = normalize(color)[1:]
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def from_rgb(r: float, g: float, b: float) -> str:
    def clamp(v: float) -> int:
        return max(0, min(255, round(v)))

    return "#{:02X}{:02X}{:02X}".format(clamp(r), clamp(g), clamp(b))


def mix(a: str, b: str, t: float) -> str:
    """Blend from a toward b by t (0 = a, 1 = b)."""
    x, y = to_rgb(a), to_rgb(b)
    return from_rgb(*(x[i] + (y[i] - x[i]) * t for i in range(3)))


def lighter(color: str, t: float) -> str:
    return mix(color, WHITE, t)


def darker(color: str, t: float) -> str:
    return mix(color, BLACK, t)


def _oklab(color: str) -> tuple[float, float, float]:
    """sRGB to OKLab (Björn Ottosson's perceptual space, as CSS's oklch())."""
    def lin(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v) for v in to_rgb(color))
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def _from_oklab(L: float, a: float, b: float) -> tuple[float, float, float] | None:
    """OKLab to sRGB (0-255 floats), or None if the colour is outside sRGB."""
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
           -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)
    if any(v < -1e-4 or v > 1 + 1e-4 for v in lin):
        return None
    def enc(v: float) -> float:
        v = min(1.0, max(0.0, v))
        return 255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)
    return tuple(enc(v) for v in lin)


def _max_chroma(L: float, hue: float) -> float:
    """The most chroma sRGB can show at this OKLab lightness and hue (radians)."""
    import math
    lo, hi = 0.0, 0.5
    for _ in range(26):
        mid = (lo + hi) / 2
        if _from_oklab(L, mid * math.cos(hue), mid * math.sin(hue)) is None:
            hi = mid
        else:
            lo = mid
    return lo


def saturate(color: str, amount: float) -> str:
    """The colour more vivid, keeping its hue and how light it looks (OKLCH):
    `amount` (0-1) is how far toward the most vivid the screen can show at that
    hue and lightness (1 = fully vivid); negative toward grey (-1 = grey). So it
    never goes past what a screen shows, whatever the colour (xl_cheese: a
    muted teal turned into a vivid coral with spin and lighter)."""
    import math
    L, a, b = _oklab(color)
    chroma, hue = math.hypot(a, b), math.atan2(b, a)
    amount = max(-1.0, min(1.0, amount))
    if chroma < 1e-6:                    # a grey has no hue to strengthen
        return normalize(color)
    if amount >= 0:
        chroma += (_max_chroma(L, hue) - chroma) * amount
    else:
        chroma *= 1 + amount
    rgb = _from_oklab(L, chroma * math.cos(hue), chroma * math.sin(hue)) or to_rgb(color)
    return from_rgb(*rgb)


def spin(color: str, degrees: float) -> str:
    """The colour with its hue turned by `degrees` (360 = all the way round;
    180 = the opposite colour, 120 / 240 triadic, ±30 neighbours), keeping how
    light it looks: turned in OKLCH, as CSS's oklch(), so a spun accent is as
    strong as the accent and text that reads on one reads on the other. A hue
    the screen can't show at that lightness and strength loses strength
    (chroma), never lightness (xl_cheese: a second accent that follows the
    first)."""
    import math
    L, a, b = _oklab(color)
    chroma, hue = math.hypot(a, b), math.atan2(b, a) + math.radians(degrees)
    lo, hi = 0.0, chroma
    rgb = _from_oklab(L, chroma * math.cos(hue), chroma * math.sin(hue))
    if rgb is None:                     # out of gamut: the most chroma that fits
        for _ in range(24):
            mid = (lo + hi) / 2
            if _from_oklab(L, mid * math.cos(hue), mid * math.sin(hue)) is None:
                hi = mid
            else:
                lo = mid
        rgb = _from_oklab(L, lo * math.cos(hue), lo * math.sin(hue)) or to_rgb(color)
    return from_rgb(*rgb)


# the accent's own text: light on accents at or below this luminance
LIGHT_TEXT_BELOW = 0.55
# text on a face a style works out (spin(), saturate(), a hover...): a vivid
# face (OKLCH chroma at least VIVID) takes light text whenever it still reads
# at LIGHT_TEXT_CONTRAST, as accents do (xl_cheese's coral #FF7969 got dark
# text from a plain contrast count, white as an accent); greys and pale faces
# take whichever text reads best (white on a light grey didn't)
VIVID = 0.08
LIGHT_TEXT_CONTRAST = 2.5


def text_on(face: str, text: str, accent_fg: str) -> str:
    """Which text goes on a face a style chose: light text on a vivid face if
    it reads well enough, else whichever of text / text-on-accent reads best."""
    import math
    light = max((text, accent_fg), key=luminance)
    if luminance(light) <= 0.5:
        light = WHITE
    _L, a, b = _oklab(face)
    if math.hypot(a, b) >= VIVID and contrast(face, light) >= LIGHT_TEXT_CONTRAST:
        return light
    return max((text, accent_fg), key=lambda c: contrast(c, face))


def luminance(color: str) -> float:
    """WCAG relative luminance."""

    def channel(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(v) for v in to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def rgb_triplet(color: str) -> str:
    """'250, 133, 98' for use inside rgba()."""
    return ", ".join(str(v) for v in to_rgb(color))


def rgba(color: str, alpha: float) -> str:
    alpha = max(0.0, min(1.0, alpha))
    return f"rgba({rgb_triplet(color)}, {round(alpha, 3):g})"


def overlay(color: str, under: str) -> str:
    """The most see-through rgba() that, laid over under, looks exactly like
    color: what's behind a translucent surface keeps showing through it."""
    c, u = to_rgb(color), to_rgb(under)
    need = max([(x - y) / (255 - y) if x > y else (y - x) / y if x < y else 0.0
                for x, y in zip(c, u) if (x > y and y < 255) or (x < y and y > 0)] or [0.0])
    if need <= 0:
        return rgba(color, 0)
    rgb = [round(min(255, max(0, y + (x - y) / need))) for x, y in zip(c, u)]
    return f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, {round(need, 3):g})"


# --------------------------------------------------------------------------
# Gradients (spec section 4)
# --------------------------------------------------------------------------

def scale_shadow(shadow: str, factor: float) -> str:
    """A CSS box-shadow list with every colour's alpha times factor (0: none)."""
    import re
    if not shadow or shadow.strip() == "none":
        return shadow
    if factor <= 0:
        return "none"

    def rgba(m: re.Match) -> str:
        r, g, b, a = m.group(1), m.group(2), m.group(3), float(m.group(4))
        return f"rgba({r}, {g}, {b}, {round(a * factor, 3):g})"

    def hexc(m: re.Match) -> str:
        r, g, b = to_rgb("#" + m.group(1))
        return f"rgba({r}, {g}, {b}, {round(factor, 3):g})"
    out = re.sub(r"rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)\s*\)", rgba, shadow)
    return re.sub(r"#([0-9A-Fa-f]{6})\b", hexc, out)


def gradient(color: str, amount: float) -> tuple[str, str]:
    """One soft top-to-bottom shade, skewed darker so tops don't wash out.

    amount is 0..1 (the Gradient slider / 100).
    """
    return lighter(color, 0.10 * amount), darker(color, 0.20 * amount)


GRADIENT_SHAPES = ("smooth", "split", "glass", "inverted")
# inverted: its settings and defaults (xl_cheese's "shallow" panel bar)
INVERTED_DEFAULTS = {"inverted_edge": 0.10, "inverted_glow": 0.6, "inverted_shade": 0.35}


def gradient_stops(top: str, bottom: str, shape: str = "smooth", step: float = 0.4,
                   glass_return: float = 0.4, edge: float = 0.10, glow: float = 0.6,
                   shade: float = 0.35) -> list[tuple[float, str]]:
    """A top-to-bottom face as (offset 0-1, colour) stops.

    smooth  top fading to bottom
    split   a glossy face, as in Clearlooks Gummy / Phenix: the top half fades
            gently, then a crisp step at the middle (two stops at 50%) and the
            bottom half fades on to the bottom colour. `step` (0-1) is how much
            of the top half's fade is saved for that step: 0 = smooth, 1 = a flat
            top half and the whole first half of the fade in one step.
    glass   light reflected from below, as xl_cheese's GTK 2 xl_cheeselooks: the
            top half fades from the top colour toward the darkest, a step down to
            the darkest at the middle, then the bottom half fades back *lighter*.
            `step` as for split (0 = no step, a smooth dip); `glass_return` (0-1)
            is how far the bottom half climbs back toward the top colour.
    inverted lit from below (xl_cheese's panel bar): a bright line along the top
            edge, a quick dip to the bottom colour, a long climb back to the top
            colour, then a dark line along the bottom edge. `edge` (0-0.5) is
            how far each edge reaches in (0.10 shallow, 0.15 deep); `glow` (0-1)
            how bright the top edge is (0 = the top colour, 1 = white); `shade`
            (0-1) how dark the bottom edge is (0 = the bottom colour, 1 = black).
    """
    if top == bottom:
        return [(0.0, top), (1.0, bottom)]
    if shape == "split":
        upper = mix(top, bottom, 0.5 * (1 - step))   # where the top half ends
        middle = mix(top, bottom, 0.5)               # where the bottom half starts
        return [(0.0, top), (0.5, upper), (0.5, middle), (1.0, bottom)]
    if shape == "inverted":
        e = max(0.0, min(0.5, edge))
        return [(0.0, lighter(top, glow)), (e, bottom), (1 - e, top), (1.0, darker(bottom, shade))]
    if shape == "glass":
        upper = mix(top, bottom, 1 - 0.5 * step)     # the top half ends just above the darkest
        end = mix(bottom, top, glass_return)          # the bottom edge, lighter again
        return [(0.0, top), (0.5, upper), (0.5, bottom), (1.0, end)]
    return [(0.0, top), (1.0, bottom)]


def inverted_run(top: str, bottom: str, edge: float = 0.10, glow: float = 0.6) -> list[tuple[float, str]]:
    """inverted for a surface that sits on another, with no dark bottom edge
    (xl_cheese: the title bar, tabs): the bright top edge fades into a dip, and
    the dip climbs all the way to the bottom colour, so it joins what's under
    it. The dip is as far below the bottom colour as the top colour is above."""
    if top == bottom:
        return [(0.0, lighter(top, glow)), (max(0.0, min(0.5, edge)), top), (1.0, bottom)]
    dip = from_rgb(*(2 * b - a for a, b in zip(to_rgb(top), to_rgb(bottom))))
    return [(0.0, lighter(top, glow)), (max(0.0, min(0.5, edge)), dip), (1.0, bottom)]


def stops_css(stops: list[tuple[float, str]]) -> str:
    """Gradient stops as a top-to-bottom CSS gradient."""
    parts = [stops[0][1]] + [f"{c} {o * 100:g}%" for o, c in stops[1:-1]] + [stops[-1][1]]
    return f"linear-gradient(to bottom, {', '.join(parts)})"


def gradient_css(top: str, bottom: str, shape: str = "smooth", step: float = 0.4,
                 glass_return: float = 0.4, edge: float = 0.10, glow: float = 0.6,
                 shade: float = 0.35) -> str:
    """The face as a CSS gradient (see gradient_stops)."""
    stops = gradient_stops(top, bottom, shape, step, glass_return, edge, glow, shade)
    parts = [stops[0][1]] + [f"{c} {o * 100:g}%" for o, c in stops[1:-1]] + [stops[-1][1]]
    return f"linear-gradient(to bottom, {', '.join(parts)})"


def title_gradient(color: str, amount: float) -> tuple[str, str]:
    """Title bar: lighter top, bottom exactly the menubar/toolbar color."""
    return lighter(color, 1.00 * amount), color


# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

def stand_out(select: str, surfaces: tuple[str, ...], fg: str,
              least: float = 1.3, target: float = 1.5) -> str:
    """The selection color, moved until it stands out from the surfaces it's
    drawn on. An accent about as light as the background (xl_cheese's Cobalt:
    a dark blue on blue-grey) made selections hard to see. Below `least` it
    steps away from the surfaces (darker if it's darker than them, else
    lighter) to `target`, keeping the text on it (fg) readable at 2.6:1; only
    if that can't work does it try the other way. Every built-in theme is above
    `least` and keeps its color. Used for GTK selections and the editor scheme."""
    def worst(c: str) -> float:
        return min(contrast(c, s) for s in surfaces)
    if worst(select) >= least:
        return select
    below = luminance(select) <= sum(luminance(s) for s in surfaces) / len(surfaces)
    best = select
    for move in ((darker, lighter) if below else (lighter, darker)):
        for step in range(1, 26):
            c = move(select, step * 0.03)
            if contrast(c, fg) < 2.6:
                break
            if worst(c) >= target:
                return c
            if worst(c) > worst(best):
                best = c
    return best


def derive(accent: str, bg: str, text: str, hover: float = 1.0,
           button_face: str | None = None, surfaces: dict[str, str] | None = None) -> dict[str, str]:
    """Work out the full palette from the three picks.

    hover scales every hover step together (Hover strength slider / 50):
    1.0 is the default, 0 means hovers don't change color, 2.0 doubles them.
    """
    accent, bg, text = normalize(accent), normalize(bg), normalize(text)
    dark = luminance(bg) < luminance(text)

    def pick(light_value: str, dark_value: str) -> str:
        return dark_value if dark else light_value

    def lift(surface: str, amount: float) -> str:
        """Hover for raised surfaces. Light themes go lighter (as Mint-Y does);
        a surface already at white has no room, so it goes slightly darker.
        Dark themes go toward the text color, which is lighter there."""
        if dark:
            return mix(surface, text, amount * hover)
        if luminance(surface) > 0.97:
            return mix(surface, text, 0.05 * hover)
        return mix(surface, WHITE, min(1.0, amount * hover))

    if luminance(accent) > LIGHT_TEXT_BELOW:
        accent_fg = darker(bg, 0.2) if dark else mix(text, BLACK, 0.3)
    else:
        accent_fg = WHITE

    select = accent
    if accent_fg == WHITE:
        for _ in range(8):
            if contrast(select, WHITE) >= 2.6:
                break
            select = darker(select, 0.04)

    base = pick(mix(bg, WHITE, 0.75), darker(bg, 0.18))
    # each surface gets its own check: a list darker than the sidebar can need a
    # stronger selection while the sidebar's already stands out (Cobalt)
    sidebar = pick(mix(bg, text, 0.035), mix(bg, text, 0.03))
    surfaces = {k: normalize(v) for k, v in (surfaces or {}).items()}   # a style's [palette]
    base, sidebar = surfaces.get("base", base), surfaces.get("sidebar", sidebar)
    sidebar_select = stand_out(select, (sidebar,), accent_fg)
    select = stand_out(select, (base, bg), accent_fg)

    header = surfaces.get("header", mix(bg, text, 0.066))   # Mint-Y's toolbar shade: #E8E8E8 on the default colors
    # light buttons rest a little below white so hover has room to go lighter
    button = pick(mix(bg, WHITE, 0.30), mix(bg, text, 0.08))
    if button_face:      # a style's button color: the face, and the hover worked out from it
        button = normalize(button_face)
    border_strong = pick(mix(bg, text, 0.30), mix(bg, text, 0.26))
    menu_bg = surfaces.get("menu", base)                       # GTK menus: content color, as Mint-Y
    shell_menu_bg = pick(mix(bg, text, 0.03), mix(bg, text, 0.04))  # Cinnamon menus and popups
    fav_bg = pick(mix(bg, text, 0.075), mix(bg, text, 0.09))

    return {
        "accent": accent,
        "bg": bg,
        "text": text,
        "accent_fg": accent_fg,
        "select": select,
        "accent_hover": lighter(accent, 0.12),
        "accent_press": darker(accent, 0.14),
        "base": base,
        "button": button,
        "button_hover": pick(lift(button, 0.80), lift(button, 0.06)),
        "header": header,
        "menubar_hover": mix(header, text, 0.09 * hover),
        # hover for buttons that aren't drawn at rest (toolbar, title buttons) and
        # unselected tabs: lighter than the toolbar, but not as bright as a full button hover
        "flat_hover": pick(lift(header, 0.50), lift(header, 0.08)),
        "sidebar": sidebar,
        "sidebar_select": sidebar_select,
        "sidebar_hover": pick(mix(bg, text, 0.035 + 0.105 * hover), mix(bg, text, 0.03 + 0.10 * hover)),
        "hover": pick(mix(bg, text, 0.07 * hover), mix(bg, text, 0.08 * hover)),
        # pressed and toggled: darker on light themes; on dark ones too, into a
        # well below the surface (toward the text color would look raised)
        "pressed": pick(mix(bg, text, 0.13), darker(bg, 0.16)),
        "border": pick(mix(bg, text, 0.20), mix(bg, text, 0.16)),
        "border_strong": border_strong,
        # hovered borders: darker on light themes, lighter on dark (both toward text)
        "border_hover": mix(border_strong, text, 0.15 * hover),
        "trough": pick(mix(bg, text, 0.12), mix(bg, text, 0.14)),
        # an off switch hovered: its track a step lighter, as a button's face is
        "trough_hover": pick(mix(mix(bg, text, 0.12), WHITE, min(1.0, 0.45 * hover)),
                             mix(mix(bg, text, 0.14), text, 0.10 * hover)),
        # scrollbar thumb at rest and hovered (Mint-Y's; dragging uses the accent)
        "scroll_slider": mix(bg, text, 0.421),
        "scroll_hover": mix(bg, text, 0.31),
        "text_dim": mix(text, bg, 0.38),
        "menu_bg": menu_bg,
        "menu_hover": mix(menu_bg, text, 0.10 * hover),
        "shell_menu_bg": shell_menu_bg,
        "shell_menu_hover": mix(shell_menu_bg, text, 0.10 * hover),
        "fav_bg": fav_bg,
        "fav_hover": mix(fav_bg, text, 0.10 * hover),
        "panel": pick(mix(bg, WHITE, 0.25), mix(bg, text, 0.03)),
        "pb_rest": pick(mix(bg, text, 0.15), mix(bg, text, 0.13)),
        "pb_hover": pick(lift(bg, 0.50), mix(bg, text, 0.13 + 0.09 * hover)),
        "pb_edge": pick(mix(bg, text, 0.35), darker(bg, 0.45)),
        "pb_focus": accent,
        "pb_progress": darker(accent, 0.25),
        "pb_attention": pick(mix(bg, ATTENTION_RED, 0.36), mix(bg, ATTENTION_RED, 0.50)),
        "pb_attention_edge": mix(bg, "#B8322B", 0.6),
        "knob": pick(WHITE, mix(bg, text, 0.75)),
        "destructive": DESTRUCTIVE,
        "destructive_fg": WHITE,
        "white": WHITE,
        "black": BLACK,
    }


def is_dark(palette: dict[str, str]) -> bool:
    return luminance(palette["bg"]) < luminance(palette["text"])


def terminal_colors(theme: dict[str, str], bg: str | None, text: str | None) -> dict[str, str]:
    """Terminal follows the theme (content area + text) unless colors are given."""
    t_bg = normalize(bg) if bg else theme["base"]
    t_text = normalize(text) if text else theme["text"]
    dark = luminance(t_bg) < luminance(t_text)
    accent = theme["accent"]
    return {
        "bg": t_bg,
        "text": t_text,
        "cursor": accent,
        "prompt": lighter(accent, 0.10) if dark else darker(accent, 0.25),
    }


def readability_warnings(palette: dict[str, str], label: str = "Theme") -> list[str]:
    """Plain-language warnings; never blocking."""
    notes = []
    c = contrast(palette["text"], palette["bg"])
    if c < 4.5:
        notes.append(f"{label} text is hard to read on its background "
                     f"(contrast {c:.1f}:1, aim for 4.5 or more).")
    if contrast(palette["accent"], palette["bg"]) < 1.5:
        notes.append(f"{label} accent nearly disappears against the background.")
    if contrast(palette["accent_fg"], palette["select"]) < 2.5:
        notes.append(f"{label} text on selected items is faint.")
    return notes
