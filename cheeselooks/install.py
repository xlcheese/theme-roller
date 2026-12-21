"""Write the generated theme safely.

Render into a temporary folder next to the theme, check it, keep a copy of
the current theme as "last good", then swap the new one in. If anything
fails before the swap, the installed theme is untouched.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from . import reload, render, thumbnail

REQUIRED_FILES = ("index.theme",)


class InstallError(RuntimeError):
    pass


def _remove(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif path.exists() or path.is_symlink():
        path.unlink()


def build(template_dir: Path, tokens: dict[str, str], out_dir: Path) -> list[Path]:
    """Render templates into out_dir (which must not exist yet) and check the result."""
    if out_dir.exists():
        raise InstallError(f"{out_dir} already exists")
    out_dir.mkdir(parents=True)
    written = render.render_tree(template_dir, out_dir, tokens)
    if tokens.get("accent"):
        # Mint's Themes settings thumbnail: the comet in the theme's colours
        thumbnail.write(out_dir, tokens["accent"])
    for name in REQUIRED_FILES:
        if not (out_dir / name).is_file():
            raise InstallError(f"generated theme is missing {name}")
    for path in written:
        if path.suffix in (".css", ".xml", ".theme", ".svg") and "{{" in path.read_text(encoding="utf-8"):
            raise InstallError(f"{path.relative_to(out_dir)} still contains a placeholder")
    return written


def _keep_login_assets(old: Path, new: Path) -> None:
    """On Wayland, Cinnamon's Muffin reads window borders once, at login, and
    keeps drawing older apps' (Xwayland) title bars from that theme's CSS. Its
    window button images are named after their colors, so an Apply took away
    the files it still pointed at and those buttons lost their glyphs
    (xl_cheese, Mint 27 beta). Keep the earlier images until the next login:
    a login loads the current theme, so after one nothing is carried over."""
    marker = new.parent / f".{new.name}.session"
    session = os.environ.get("XDG_SESSION_ID", "")
    try:
        same_login = marker.read_text(encoding="utf-8").strip() == session
    except OSError:
        same_login = False
    if reload.wayland() and session:
        if same_login and old.is_dir():
            for sub in ("gtk-3.0/assets",):
                src, dst = old / sub, new / sub
                if src.is_dir() and dst.is_dir():
                    for f in src.iterdir():
                        if f.is_file() and not (dst / f.name).exists():
                            shutil.copy2(f, dst / f.name)
        marker.write_text(session + "\n", encoding="utf-8")


def _same(a: Path, b: Path) -> bool:
    try:
        return a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes()
    except OSError:
        return False


def sync_into(src: Path, dst: Path) -> None:
    """Make dst hold exactly what src holds, changing files where they are:
    new and changed files written in place, files src doesn't have removed.
    dst itself stays. MATE's Appearance watches the files inside each theme
    folder; swapping the folder made it see the theme deleted ("the required
    GTK+ theme 'Theme-Roller' is not installed") and drop it from Custom
    (xl_cheese, Mint MATE 27 beta)."""
    dst.mkdir(parents=True, exist_ok=True)
    for item in sorted(src.rglob("*")):
        rel = item.relative_to(src)
        target = dst / rel
        if item.is_symlink():
            if not (target.is_symlink() and os.readlink(target) == os.readlink(item)):
                _remove(target)
                target.symlink_to(os.readlink(item))
        elif item.is_dir():
            if target.exists() and not target.is_dir():
                _remove(target)
            target.mkdir(exist_ok=True)
        elif not _same(item, target):
            if target.is_dir() or target.is_symlink():
                _remove(target)
            shutil.copyfile(item, target)     # rewritten in place, not replaced
    for item in sorted(dst.rglob("*"), reverse=True):    # deepest first
        if not (item.is_symlink() or item.exists()):
            continue
        if not (src / item.relative_to(dst)).exists() and not (src / item.relative_to(dst)).is_symlink():
            _remove(item)


def install(template_dir: Path, tokens: dict[str, str], theme_dir: Path,
            last_good: Path, settings: dict | None = None) -> list[Path]:
    """Generate and swap in the theme. Returns the files written."""
    theme_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = theme_dir.with_name(f".{theme_dir.name}.new")
    if not reload.USE_SWAP:
        # MATE lists any theme folder that appears in ~/.themes, hidden or not:
        # build it out of sight (it's copied in, not renamed, there)
        staging = last_good.parent / f"{theme_dir.name}.new"
        staging.parent.mkdir(parents=True, exist_ok=True)
    old = theme_dir.with_name(f".{theme_dir.name}.old")
    _remove(staging)
    _remove(old)
    try:
        written = build(template_dir, tokens, staging)
    except Exception:
        _remove(staging)
        raise

    if theme_dir.exists():
        _remove(last_good)
        last_good.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(theme_dir, last_good / "theme", symlinks=True)
        previous = theme_dir.parent / f".{theme_dir.name}.settings.json"
        if previous.exists():
            shutil.copy2(previous, last_good / "settings.json")
    if theme_dir.is_dir() and not reload.USE_SWAP:
        # MATE: the files changed where they are (see sync_into)
        sync_into(staging, theme_dir)
        _remove(staging)
    else:
        if theme_dir.exists():
            theme_dir.rename(old)
        staging.rename(theme_dir)
        _keep_login_assets(old, theme_dir)
        _remove(old)

    if settings is not None:
        (theme_dir.parent / f".{theme_dir.name}.settings.json").write_text(
            json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return [theme_dir / p.relative_to(staging) for p in written]


def revert(theme_dir: Path, last_good: Path) -> dict | None:
    """Put the last good theme back. Returns its settings if they were saved."""
    saved = last_good / "theme"
    if not saved.is_dir():
        raise InstallError("there is no earlier theme to go back to yet")
    old = theme_dir.with_name(f".{theme_dir.name}.old")
    _remove(old)
    if theme_dir.is_dir() and not reload.USE_SWAP:
        sync_into(saved, theme_dir)          # MATE: in place (see sync_into)
    else:
        if theme_dir.exists():
            theme_dir.rename(old)
        shutil.copytree(saved, theme_dir, symlinks=True)
        _remove(old)
    settings_path = last_good / "settings.json"
    if settings_path.exists():
        data = json.loads(settings_path.read_text(encoding="utf-8"))
        shutil.copy2(settings_path, theme_dir.parent / f".{theme_dir.name}.settings.json")
        return data
    return None
