#!/usr/bin/env python3
"""Make the theme thumbnail master from xl_cheese's comet artwork.

    python3 tools/make_thumbnail.py        (needs Pillow and numpy)

Reads data/thumbnails/comet-source.webp (the comet: the icon's swirl with its
strands streaming left, on a transparent background) and writes
data/thumbnails/comet.png: 120x35, Mint's Themes settings thumbnail size,
filling the width (a little of the upper-left wisps trimmed, the swirl whole).

The artwork was painted for a white background, so its wisp tips fade to near
white and showed as white streaks on dark buttons: near-white parts are made
see-through (their colour without the white); coloured strands stay as painted.

Then it's made as vivid as the app icon (xl_cheese, 3 Dec 2026: "the exact
same change" as the icon's new painting): each pixel's lightness and saturation
are mapped so their spread matches the icon's (quantile matching on HLS
lightness and saturation; hue and transparency kept). The icon's 256px PNG is
the reference, so run tools/make_icon.sh first.

At Apply, cheeselooks/thumbnail.py recolours this master toward the theme's
accent and writes it as the gtk-3.0, cinnamon and metacity-1 thumbnails.
"""
from pathlib import Path

import colorsys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "thumbnails" / "comet-source.webp"
OUT = ROOT / "data" / "thumbnails" / "comet.png"
W, H = 120, 35
ART = (0, 249, 1449, 803)          # the artwork's box in the source
ICON = ROOT / "data" / "icons" / "xl-cheeselooks-256.png"


def hls(rgb: np.ndarray) -> np.ndarray:
    return np.array([colorsys.rgb_to_hls(*px) for px in rgb])


def match(values: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Each value moved to the reference's value at the same rank."""
    ranks = values.argsort().argsort() / max(len(values) - 1, 1)
    return np.quantile(reference, ranks)


def as_vivid_as_the_icon(thumb: Image.Image) -> Image.Image:
    px = np.asarray(thumb).astype(float) / 255
    icon = np.asarray(Image.open(ICON).convert("RGBA")).reshape(-1, 4).astype(float) / 255
    ref = hls(icon[icon[:, 3] > 0.8][:, :3])
    flat = px.reshape(-1, 4)
    shown = flat[:, 3] > 0.02                          # the comet, not the empty background
    h = hls(flat[shown, :3])
    h[:, 1] = match(h[:, 1], ref[:, 1])
    h[:, 2] = match(h[:, 2], ref[:, 2])
    flat[shown, :3] = np.array([colorsys.hls_to_rgb(*c) for c in h])
    return Image.fromarray((flat.reshape(px.shape) * 255).round().astype("uint8"), "RGBA")


def main() -> None:
    im = np.asarray(Image.open(SRC).convert("RGBA")).astype(float) / 255
    rgb, a = im[..., :3], im[..., 3:4]
    shown = a * rgb + (1 - a)                       # as it looks on white
    alpha = (1 - shown).max(axis=2, keepdims=True)  # colour to alpha from white
    col = np.where(alpha > 1e-4, 1 - (1 - shown) / np.maximum(alpha, 1e-4), 0)
    white = shown.min(axis=2, keepdims=True)
    k = np.clip((white - 0.62) / 0.28, 0, 1)        # near white: see-through
    out_rgb = rgb * (1 - k) + col * k
    out_a = a * (1 - k) + alpha * k
    art = Image.fromarray((np.dstack([np.clip(out_rgb, 0, 1), np.clip(out_a, 0, 1)]) * 255)
                          .round().astype("uint8"), "RGBA").crop(ART)
    need = round(art.width * H / W)                 # fill the width
    top = art.height - need - 6
    thumb = art.crop((0, top, art.width, top + need)).resize((W, H), Image.LANCZOS)
    thumb = as_vivid_as_the_icon(thumb)
    thumb.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
