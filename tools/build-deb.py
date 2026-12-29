#!/usr/bin/env python3
"""Build the Theme Roller .deb package.

    tools/build-deb.py                 writes dist/theme-roller_<version>_all.deb
    tools/build-deb.py --stage DIR     only puts the files in place under DIR: what
                                       debian/rules runs for the official build (the
                                       PPA), so both packages hold the same files

The version comes from cheeselooks/__init__.py. The maintainer is your git
name and email (git config user.name / user.email), or MAINTAINER="Name
<email>" in the environment. Needs dpkg-deb (Mint has it).

What goes where:

  /usr/bin/theme-roller                         the command (opens the app)
  /usr/share/theme-roller/                      the program and everything it reads:
      cheeselooks/ templates/ styles/ presets/ po/ data/
  /usr/share/applications/io.github.xlcheese.ThemeRoller.desktop     the menu entry
  /usr/share/icons/hicolor/*/apps/io.github.xlcheese.ThemeRoller.*   its icon
  /usr/share/metainfo/io.github.xlcheese.ThemeRoller.metainfo.xml    for Software Manager
  /usr/share/pixmaps/theme-roller.png           its icon again, by the package's name: Software
                                                Manager looks for an apt package's icon only there
                                                or in the icon theme under the package's name
  /etc/xdg/autostart/theme-roller-watch.desktop the theme watcher, at login (it does
                                                nothing for people who never applied; not a
                                                conffile, so uninstalling removes it, not only purging)
  /usr/share/doc/theme-roller/                  copyright, README

Uninstalling removes all of these. What Theme Roller wrote in a home folder
(the theme, colors in apps) is taken off with "theme-roller remove", or
About → Remove from my desktop…, before uninstalling.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_ID = "io.github.xlcheese.ThemeRoller"
PACKAGE = "theme-roller"
SHARE = Path("usr/share") / PACKAGE
DEPENDS = "python3 (>= 3.11), python3-gi, gir1.2-gtk-3.0, gir1.2-pango-1.0, libglib2.0-bin, procps"
RECOMMENDS = "qt5ct"
SUGGESTS = "flatpak"

DESCRIPTION = """\
Good ol' fashioned Linux desktop theming for your Linux Mint Cinnamon desktop
 Theme Roller is a complete custom theme generation tool for your Linux
 Mint Cinnamon desktop. It aims to bring a unified look to your desktop
 by theming every kind of app you use (GTK 3, GTK 4 and libadwaita),
 along with the Cinnamon panel, the main menu and the window borders.
 .
 Choose your colors, turn some knobs and dials, then click Apply. Your
 entire desktop theme changes within a second. You can make endless color
 and style changes from just living on the first few tabs of Theme
 Roller. If you want to dive deeper, click through the rest of the tabs,
 which include the Cinnamon panel and menu, Window Borders, Terminal,
 Icons, and other widgets if you want them.
 .
 It also brings your theme to the apps that don't follow Linux Mint's
 theme on their own: Flatpak, GNOME-style and Qt apps, and your text
 editor.
"""

DESKTOP = f"""\
[Desktop Entry]
Type=Application
Name=Theme Roller
GenericName=Theme Maker
GenericName[de]=Themen-Ersteller
GenericName[es]=Creador de temas
GenericName[fr]=Créateur de thèmes
GenericName[it]=Creatore di temi
GenericName[nl]=Themamaker
GenericName[pt_BR]=Criador de temas
GenericName[ru]=Создание тем
GenericName[sv]=Temaskapare
Comment=Style your desktop: colors, shapes, panel and window borders
Comment[de]=Gestalte deinen Desktop: Farben, Formen, Leiste und Fensterrahmen
Comment[es]=Dale estilo a tu escritorio: colores, formas, panel y bordes de ventana
Comment[fr]=Personnalisez votre bureau : couleurs, formes, panneau et bordures de fenêtre
Comment[it]=Dai stile al tuo desktop: colori, forme, pannello e bordi delle finestre
Comment[nl]=Geef je bureaublad stijl: kleuren, vormen, paneel en vensterranden
Comment[pt_BR]=Dê estilo à sua área de trabalho: cores, formas, painel e bordas de janela
Comment[ru]=Оформите свой рабочий стол: цвета, формы, панель и рамки окон
Comment[sv]=Styla ditt skrivbord: färger, former, panel och fönsterkanter
Exec=theme-roller
Icon={APP_ID}
Terminal=false
StartupNotify=true
Categories=Settings;DesktopSettings;GTK;
Keywords=theme;colour;color;accent;appearance;cinnamon;gtk;style;icons;
"""

AUTOSTART = """\
[Desktop Entry]
Type=Application
Name=Theme Roller theme watcher
Comment=Takes Theme Roller's colors out of apps when you pick another theme
Exec=theme-roller watch
NoDisplay=true
X-GNOME-Autostart-enabled=true
"""

METAINFO = f"""\
<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>{APP_ID}</id>
  <name>Theme Roller</name>
  <summary>Good ol&apos; fashioned Linux desktop theming for your Linux Mint Cinnamon desktop</summary>
  <metadata_license>CC0-1.0</metadata_license>
  <project_license>GPL-3.0-or-later</project_license>
  <developer id="io.github.xlcheese"><name>Wesley Hayslip</name></developer>
  <description>
    <p>Theme Roller is a complete custom theme generation tool for your Linux Mint Cinnamon desktop. It aims to bring a unified look to your desktop by theming every kind of app you use (GTK 3, GTK 4 and libadwaita), along with the Cinnamon panel, the main menu and the window borders.</p>
    <p>Choose your colors, turn some knobs and dials, then click Apply. Your entire desktop theme changes within a second. You can make endless color and style changes from just living on the first few tabs of Theme Roller. If you want to dive deeper, click through the rest of the tabs, which include the Cinnamon panel and menu, Window Borders, Terminal, Icons, and other widgets if you want them.</p>
    <p>It also brings your theme to the apps that don't follow Linux Mint's theme on their own: Flatpak, GNOME-style and Qt apps, and your text editor.</p>
  </description>
  <launchable type="desktop-id">{APP_ID}.desktop</launchable>
  <url type="homepage">https://github.com/xlcheese/theme-roller</url>
  <url type="bugtracker">https://github.com/xlcheese/theme-roller/issues</url>
  <content_rating type="oars-1.1"/>
</component>
"""

LAUNCHER = f"""\
#!/usr/bin/python3
\"\"\"Theme Roller: no arguments opens the app; otherwise the command line
(theme-roller --help).\"\"\"
import sys

sys.path.insert(0, "/{SHARE}")
if len(sys.argv) > 1:
    from cheeselooks.cli import main
else:
    from cheeselooks.app import main
sys.exit(main())
"""

POSTINST = f"""\
#!/bin/sh
set -e
# faster starts: compile the program once, here
python3 -m compileall -q /{SHARE}/cheeselooks >/dev/null 2>&1 || true
"""

PRERM = f"""\
#!/bin/sh
set -e
rm -rf /{SHARE}/cheeselooks/__pycache__
"""


def version() -> str:
    text = (ROOT / "cheeselooks" / "__init__.py").read_text(encoding="utf-8")
    v = re.search(r'__version__\s*=\s*"([^"]+)"', text).group(1)
    return re.sub(r"\.?(dev|a|b|rc)(\d*)$", r"~\1\2", v)       # e.g. 1.0.0.dev0 -> 1.0.0~dev0 (sorts before 1.0.0)


def maintainer() -> str:
    if os.environ.get("MAINTAINER"):
        return os.environ["MAINTAINER"]
    def git(key: str) -> str:
        try:
            return subprocess.run(["git", "config", key], capture_output=True, text=True,
                                  cwd=ROOT).stdout.strip()
        except OSError:
            return ""
    name, email = git("user.name"), git("user.email")
    if not (name and email):
        sys.exit('No maintainer: set git config user.name and user.email, or MAINTAINER="Name <email>"')
    return f"{name} <{email}>"


def copy_tree(src: Path, dest: Path, keep=lambda p: True) -> None:
    for f in sorted(src.rglob("*")):
        if f.is_dir() or "__pycache__" in f.parts or not keep(f):
            continue
        out = dest / f.relative_to(src)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out)


def write(path: Path, text: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(mode)


def copyright_file() -> str:
    gpl = "/usr/share/common-licenses/GPL-3"
    return ("Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n"
            "Upstream-Name: Theme Roller\n"
            "Source: https://github.com/xlcheese/theme-roller\n\n"
            "Files: *\n"
            "Copyright: 2026 Wesley Hayslip\n"
            "License: GPL-3.0-or-later\n"
            f" On Debian systems, the full text is in {gpl}.\n\n"
            "Files: data/icons/mint-y/* data/icons/yaru/*\n"
            "Copyright: Sam Hewitt, Alexey Varfolomeev (Mint-Y); Canonical and the Yaru contributors\n"
            "License: CC-BY-SA-4.0\n"
            " https://creativecommons.org/licenses/by-sa/4.0/\n\n"
            "Files: data/icons/breeze/*\n"
            "Copyright: the KDE contributors\n"
            "License: LGPL-3.0-or-later\n"
            " On Debian systems, the full text is in /usr/share/common-licenses/LGPL-3.\n\n"
            "Files: templates/*\n"
            "Copyright: the Linux Mint team (Mint-Y theme, which the templates are built on)\n"
            "License: GPL-3.0-or-later\n")


def stage(pkg: Path, docs: bool = True) -> None:
    """Every installed file under pkg (a package root): the program, its menu
    entry, icons, metainfo and the watcher's autostart entry. docs: the
    copyright and README too (debian/rules leaves those to debhelper)."""
    share = pkg / SHARE
    # the program and what it reads (no tests, tools, mockups or reference)
    copy_tree(ROOT / "cheeselooks", share / "cheeselooks", lambda p: p.suffix == ".py")
    for d in ("templates", "styles", "presets"):
        copy_tree(ROOT / d, share / d)
    copy_tree(ROOT / "po", share / "po", lambda p: p.suffix == ".po")
    copy_tree(ROOT / "data", share / "data",
              lambda p: p.suffix != ".desktop" and p.name != "comet-source.webp")
    write(pkg / "usr/bin/theme-roller", LAUNCHER, 0o755)
    write(pkg / "usr/share/applications" / f"{APP_ID}.desktop", DESKTOP)
    write(pkg / "usr/share/metainfo" / f"{APP_ID}.metainfo.xml", METAINFO)
    write(pkg / "etc/xdg/autostart/theme-roller-watch.desktop", AUTOSTART)
    icons = pkg / "usr/share/icons/hicolor"
    for small in sorted((ROOT / "data/icons/app").glob("*.png")):     # 16-64px, a crisp 1px edge each
        n = small.stem
        (icons / f"{n}x{n}/apps").mkdir(parents=True)
        shutil.copy2(small, icons / f"{n}x{n}/apps/{APP_ID}.png")
    (icons / "256x256/apps").mkdir(parents=True)
    shutil.copy2(ROOT / "data/icons/xl-cheeselooks-256.png", icons / f"256x256/apps/{APP_ID}.png")
    (icons / "scalable/apps").mkdir(parents=True)
    shutil.copy2(ROOT / "data/icons/xl-cheeselooks.svg", icons / f"scalable/apps/{APP_ID}.svg")
    (pkg / "usr/share/pixmaps").mkdir(parents=True)
    shutil.copy2(ROOT / "data/icons/xl-cheeselooks-256.png", pkg / f"usr/share/pixmaps/{PACKAGE}.png")
    if docs:
        doc = pkg / "usr/share/doc" / PACKAGE
        write(doc / "copyright", copyright_file())
        shutil.copy2(ROOT / "README.md", doc / "README.md")


def build(out_dir: Path) -> Path:
    ver = version()
    with tempfile.TemporaryDirectory() as tmp:
        pkg = Path(tmp) / f"{PACKAGE}_{ver}_all"
        stage(pkg)
        # control
        size = sum(f.stat().st_size for f in pkg.rglob("*") if f.is_file()) // 1024
        control = (f"Package: {PACKAGE}\n"
                   f"Version: {ver}\n"
                   "Architecture: all\n"
                   f"Maintainer: {maintainer()}\n"
                   f"Installed-Size: {size}\n"
                   f"Depends: {DEPENDS}\n"
                   f"Recommends: {RECOMMENDS}\n"
                   f"Suggests: {SUGGESTS}\n"
                   "Section: x11\n"
                   "Priority: optional\n"
                   "Homepage: https://github.com/xlcheese/theme-roller\n"
                   f"Description: {DESCRIPTION}")
        write(pkg / "DEBIAN/control", control)
        write(pkg / "DEBIAN/postinst", POSTINST, 0o755)
        write(pkg / "DEBIAN/prerm", PRERM, 0o755)
        for d in [p for p in pkg.rglob("*") if p.is_dir()] + [pkg]:
            d.chmod(0o755)
        out_dir.mkdir(parents=True, exist_ok=True)
        deb = out_dir / f"{PACKAGE}_{ver}_all.deb"
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(pkg), str(deb)],
                       check=True, stdout=subprocess.DEVNULL)
    return deb


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--stage":
        stage(Path(sys.argv[2]), docs=False)
        sys.exit(0)
    deb = build(ROOT / "dist")
    print(f"Built {deb} ({deb.stat().st_size // 1024} KB)")
