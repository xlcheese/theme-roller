#!/usr/bin/env python3
"""Package built-in themes as ordinary GTK / Cinnamon themes, to share where
people download themes (opendesktop.org, gnome-look.org): no Theme Roller
needed to use them.

    tools/export-theme.py                    every built-in theme
    tools/export-theme.py xl-Pigeon Minted   just these

Writes dist/themes/<Name>.tar.xz with themes/<Name> (for ~/.themes), its
folder icons in icons/<Name> (for ~/.icons; Mint-Y fills in every other
icon) and a README saying it was made with Theme Roller and how to install
it. Both carry the theme's own name (spaces become hyphens), not
Theme-Roller, so they sit beside what Theme Roller manages instead of
replacing it; the theme picks its icons.

What a plain theme can't carry: the colors Theme Roller gives GNOME-style
(libadwaita) apps, Flatpak apps, Qt apps and text editors. Those come from
Theme Roller's Apply. The README says so.
"""

from __future__ import annotations

import re
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cheeselooks import __version__, cli, icons, install, paths, themes, tokens  # noqa: E402

REPO_URL = "https://github.com/xlcheese/theme-roller"

README = """{name}
{rule}

A theme for Linux Mint's Cinnamon desktop: apps (GTK 3 and GTK 4), the
Cinnamon panel and menus, and window borders.

Made with Theme Roller {version}, a free tool for Linux Mint that builds
themes from your own colors and choices:
{url}

Install
-------
1. Unpack the archive, then copy its two folders into place:
     tar -xf {name}.tar.xz
     mkdir -p ~/.themes ~/.icons
     cp -r {name}/themes/{name} ~/.themes/
     cp -r {name}/icons/{name} ~/.icons/
2. Open System Settings > Themes and pick "{name}" for Applications,
   Window borders, Desktop and Icons.

Want more?
----------
With Theme Roller itself you can change every color and shape of this theme,
and it also brings your colors to apps a plain theme can't reach:
GNOME-style (libadwaita) apps, Flatpak apps, Qt apps like VLC and text
editors.

License: GPL-3.0-or-later (built on Linux Mint's Mint-Y theme).
"""


def export(theme: str, out_dir: Path) -> Path:
    name = theme.replace(" ", "-")
    data = themes.load(theme)
    style, _missing = cli.style_or_stand_in(data)
    t = tokens.build(data, style)
    t["theme_name"] = name
    t["theme_comment"] = f"Made with Theme Roller ({REPO_URL})"
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp) / name
        folder = top / "themes" / name
        install.build(paths.templates_dir(), t, folder)
        # its folder icons, under the same name; Mint-Y and the others fill in the rest
        icon_dir = top / "icons" / name
        icons.build(t, data["icons"], list(icons.FALLBACK), icon_dir)
        index = icon_dir / "index.theme"
        index.write_text(re.sub(r"^Name=.*$", f"Name={name}", index.read_text(encoding="utf-8"), count=1,
                                flags=re.M).replace("in your xl-Cheeselooks colors", f"in {name}'s colors"),
                         encoding="utf-8")
        theme_index = folder / "index.theme"
        theme_index.write_text(re.sub(r"^IconTheme=.*$", f"IconTheme={name}",
                                      theme_index.read_text(encoding="utf-8"), flags=re.M), encoding="utf-8")
        (top / "README.txt").write_text(
            README.format(name=name, rule="=" * len(name), version=__version__, url=REPO_URL),
            encoding="utf-8")
        out_dir.mkdir(parents=True, exist_ok=True)
        archive = out_dir / f"{name}.tar.xz"
        with tarfile.open(archive, "w:xz") as tar:
            tar.add(top, arcname=name)
    return archive


def main() -> int:
    names = sys.argv[1:] or [n for n, _f, builtin in themes.list_themes() if builtin]
    out = ROOT / "dist" / "themes"
    for name in names:
        archive = export(name, out)
        print(f"{archive.relative_to(ROOT)}  ({archive.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
