#!/usr/bin/env python3
"""Make the Theme Roller icon (one SVG master) from xl_cheese's painting.

    python3 tools/make_icon.py

Reads data/icons/icon-source.webp (xl_cheese, 3 Dec 2026: a more vivid
swirl) and writes data/icons/xl-cheeselooks.svg. The PNGs are rendered from
the SVG by tools/make_icon.sh. Static on purpose: the brand, not a preview of
the current colours (docs/dev/design-spec.md).

The painting's top corners are rounded and transparent, so the largest square
that fills the icon's rounded square (8..248, rx 52) without reaching them is
taken (CROP), scaled to 512px and embedded as a JPEG; the rounded square clips
it. A thin edge goes on top so the shape holds on any panel: a soft dark outer
line for light panels, a faint light inner one for dark panels.
"""

from __future__ import annotations

import base64
import io
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "icons" / "icon-source.webp"
OUT = ROOT / "data" / "icons" / "xl-cheeselooks.svg"
CROP = (17, 35, 17 + 965, 35 + 965)      # left, top, right, bottom in the 1000px painting
EMBED = 512                              # px: sharp at 256 and on HiDPI


def svg() -> str:
    img = Image.open(SOURCE).convert("RGB").crop(CROP).resize((EMBED, EMBED), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90, optimize=True, progressive=True)
    data = base64.b64encode(buf.getvalue()).decode("ascii")
    return "".join([
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'width="256" height="256" viewBox="0 0 256 256">',
        '<defs><clipPath id="c"><rect x="8" y="8" width="240" height="240" rx="52"/></clipPath></defs>',
        f'<image x="8" y="8" width="240" height="240" preserveAspectRatio="xMidYMid slice" clip-path="url(#c)" '
        f'href="data:image/jpeg;base64,{data}" xlink:href="data:image/jpeg;base64,{data}"/>',
        '<rect x="8.75" y="8.75" width="238.5" height="238.5" rx="51.25" fill="none" '
        'stroke="#000000" stroke-opacity="0.38" stroke-width="1.5"/>',
        '<rect x="10.5" y="10.5" width="235" height="235" rx="49.5" fill="none" '
        'stroke="#FFFFFF" stroke-opacity="0.30" stroke-width="1.5"/>',
        '</svg>'])


def main() -> None:
    OUT.write_text(svg(), encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
