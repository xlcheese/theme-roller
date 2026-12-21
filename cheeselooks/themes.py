"""Themes: named, complete looks.

A theme is a full set of settings (every tab) that points to one style. Many
themes can share a style. Picking a theme sets everything to that theme;
changing anything afterwards turns it into "Custom", which keeps your latest
changes until you pick another theme or save Custom under a name of its own.

    built-in themes   data/themes/*.json in the repository
    your themes       ~/.local/share/theme-roller/themes/*.json
    Custom            ~/.config/theme-roller/custom.json

A theme file holds only what differs from the defaults plus the style's own
[defaults], so a theme stays small and follows improvements to its style:

    {"format": 1, "name": "Claude", "settings": {"style": {"name": "Claude"},
                                                 "global": {"accent": "#B85A38", ...}}}

Export packs a theme into one compressed file (<name>.xltheme, a zip) with
everything another person needs: the settings, the tool and format version,
and the style folder when the theme uses one of your own styles.
"""

from __future__ import annotations

import copy
import json
import shutil
import re
import zipfile
from pathlib import Path

from . import __version__, paths, settings, styles
from .i18n import _

FORMAT = 1                 # theme file format; a newer one on import gets a warning
CUSTOM = "Custom"
MAX_NAME = 40              # characters in a theme's name (longer names don't fit the lists)
EXTENSION = ".xltheme"


def builtin_dir() -> Path:
    return paths.data_dir() / "data" / "themes"


def user_dir() -> Path:
    return paths._xdg("XDG_DATA_HOME", paths.HOME / ".local" / "share") / paths.APP_DIR / "themes"


def custom_file() -> Path:
    return paths.config_dir() / "custom.json"


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "theme"


class ThemeError(ValueError):
    """A problem with a theme, said for the person (translated in the app).
    exists: the name is already one of your themes (Save offers to replace it)."""
    def __init__(self, message: str, exists: bool = False):
        super().__init__(message)
        self.exists = exists


def _read(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("name"), str) or not isinstance(data.get("settings"), dict):
        raise ThemeError(f"{path} is not a theme file (needs a name and settings)")
    return data


def list_themes() -> list[tuple[str, Path, bool]]:
    """(name, file, built_in) for every theme; yours can't hide a built-in one."""
    out: list[tuple[str, Path, bool]] = []
    seen: set[str] = set()
    for base, builtin in ((builtin_dir(), True), (user_dir(), False)):
        if not base.is_dir():
            continue
        for f in sorted(base.glob("*.json")):
            try:
                name = _read(f)["name"]
            except (ThemeError, ValueError, OSError):
                continue
            if name in seen or name == CUSTOM:
                continue
            seen.add(name)
            out.append((name, f, builtin))
    return out


def find(name: str) -> tuple[Path, bool]:
    for n, f, builtin in list_themes():
        if n == name:
            return f, builtin
    raise ThemeError(f"no theme called '{name}'")


def expand(theme_settings: dict, style_dirs: list[Path] | None = None) -> dict:
    """A theme's full settings: the defaults, its style's [defaults], then the theme."""
    base = copy.deepcopy(settings.DEFAULTS)
    style_name = theme_settings.get("style", {}).get("name", base["style"]["name"])
    base["style"]["name"] = style_name
    try:
        style = styles.find(style_name, style_dirs or paths.style_dirs())
        base = settings.apply_style_defaults(base, style.defaults)
    except styles.StyleError:
        pass                       # missing style: the caller reports it when it loads
    return settings.from_dict(settings._deep_merge(base, theme_settings))


def load(name: str) -> dict:
    """Full settings for a named theme (or Custom), with "theme" set to its name."""
    if name == CUSTOM:
        data = load_custom()
        if data is None:
            raise ThemeError("there are no custom settings yet")
        return data
    f, _builtin = find(name)
    data = expand(_read(f)["settings"])
    data["theme"] = name
    return data


def load_custom() -> dict | None:
    f = custom_file()
    if not f.exists():
        return None
    data = settings.from_dict(json.loads(f.read_text(encoding="utf-8")))
    data["theme"] = CUSTOM
    return data


def save_custom(data: dict, based_on: str | None) -> None:
    out = copy.deepcopy(data)
    out["theme"] = CUSTOM
    out["based_on"] = based_on
    f = custom_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")


def based_on() -> str | None:
    f = custom_file()
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8")).get("based_on")
    return None


def _minimal(data: dict) -> dict:
    """Only what differs from the theme's style defaults (keeps files small)."""
    full = copy.deepcopy(data)
    full.pop("theme", None)
    full.pop("based_on", None)
    full.pop("version", None)
    base = expand({"style": {"name": full["style"]["name"]}})
    base.pop("theme", None)
    base.pop("version", None)

    def diff(a: dict, b: dict) -> dict:
        out = {}
        for k, v in a.items():
            if isinstance(v, dict) and isinstance(b.get(k), dict):
                d = diff(v, b[k])
                if d:
                    out[k] = d
            elif b.get(k) != v:
                out[k] = v
        return out
    out = diff(full, base)
    out.setdefault("style", {})["name"] = full["style"]["name"]
    return out


def save(name: str, data: dict, overwrite: bool = False) -> Path:
    """Save settings as one of your themes. Refuses built-in names and, unless
    overwrite, an existing theme of yours."""
    name = name.strip()
    if not name or name == CUSTOM:
        raise ThemeError(_("give the theme a name (not “Custom”)"))
    if len(name) > MAX_NAME:
        raise ThemeError(_("a theme's name can be up to {count} characters ({given} given)").format(
            count=MAX_NAME, given=len(name)))
    for n, f, builtin in list_themes():
        if n == name and builtin:
            raise ThemeError(_("“{theme}” is a built-in theme: choose another name").format(theme=name))
        if n == name and not overwrite:
            raise ThemeError(_("you already have a theme called “{theme}”").format(theme=name), exists=True)
    f = user_dir() / f"{slug(name)}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    doc = {"format": FORMAT, "name": name, "tool_version": __version__, "settings": _minimal(data)}
    f.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return f


def check_new_name(name: str) -> str:
    """A name a new or renamed theme can take (stripped), or ThemeError saying why not."""
    name = name.strip()
    if not name or name == CUSTOM:
        raise ThemeError(_("give the theme a name (not “Custom”)"))
    if len(name) > MAX_NAME:
        raise ThemeError(_("a theme's name can be up to {count} characters ({given} given)").format(
            count=MAX_NAME, given=len(name)))
    if any(n == name for n, _f, _b in list_themes()):
        raise ThemeError(_("there's already a theme called “{theme}”").format(theme=name))
    return name


def copy_name(name: str) -> str:
    """'<name> copy', 'copy 2', 'copy 3'... the first that's free, within MAX_NAME."""
    taken = {n for n, _f, _b in list_themes()}
    for i in range(1, 100):
        suffix = " copy" if i == 1 else f" copy {i}"
        candidate = name[:MAX_NAME - len(suffix)].rstrip() + suffix
        if candidate not in taken:
            return candidate
    raise ThemeError(_("couldn't find a free name for the copy"))


def duplicate(name: str, new_name: str | None = None) -> str:
    """Save a copy of a theme (built-in or yours) as one of your themes."""
    new_name = check_new_name(new_name or copy_name(name))
    save(new_name, load(name))
    return new_name


def rename(old: str, new: str) -> str:
    """Rename one of your themes. Custom remembers its base by name, so that
    follows the rename too."""
    f, builtin = find(old)
    if builtin:
        raise ThemeError(_("built-in themes can't be renamed: duplicate it instead"))
    new = check_new_name(new)
    doc = _read(f)
    doc["name"] = new
    target = user_dir() / f"{slug(new)}.json"
    target.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    if target.resolve() != f.resolve():
        f.unlink()
    cf = custom_file()
    if cf.exists():
        data = json.loads(cf.read_text(encoding="utf-8"))
        if data.get("based_on") == old:
            data["based_on"] = new
            cf.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return new


def delete(name: str) -> None:
    f, builtin = find(name)
    if builtin:
        raise ThemeError(_("built-in themes can't be deleted"))
    f.unlink()


# ---------------------------------------------------------------- export / import

def _folder_file() -> Path:
    return paths.config_dir() / "last-theme-folder"


def last_folder() -> Path | None:
    """The folder you last imported from or exported to, if it's still there
    (xl_cheese: Import opened the same folder every time)."""
    try:
        p = Path(_folder_file().read_text(encoding="utf-8").strip())
    except OSError:
        return None
    return p if p.is_dir() else None


def remember_folder(file: Path) -> None:
    try:
        _folder_file().parent.mkdir(parents=True, exist_ok=True)
        _folder_file().write_text(str(Path(file).resolve().parent) + "\n", encoding="utf-8")
    except OSError:
        pass                        # only a convenience

def export(name: str, data: dict, dest: Path) -> Path:
    """Write <dest> (.xltheme, a zip): theme.json, plus the style folder when the
    theme uses one of your own styles (built-in styles ship with the tool)."""
    dest = Path(dest)
    if dest.suffix != EXTENSION:
        dest = dest.with_suffix(EXTENSION)
    style_name = data["style"]["name"]
    style = styles.find(style_name, paths.style_dirs())
    builtin_styles = (paths.data_dir() / "styles").resolve()
    own_style = style.path is not None and builtin_styles not in style.path.resolve().parents
    doc = {"format": FORMAT, "name": name, "tool_version": __version__,
           "style_included": own_style, "settings": _minimal(data)}
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("theme.json", json.dumps(doc, indent=2) + "\n")
        if own_style:
            folder = style.path.parent
            for f in sorted(folder.rglob("*")):
                if f.is_file():
                    z.write(f, f"style/{f.relative_to(folder)}")
    return dest


def _read_xltheme(src: Path) -> tuple[dict, list[str]]:
    with zipfile.ZipFile(src) as z:
        names = z.namelist()
        if "theme.json" not in names:
            raise ThemeError(_("{file} isn't a Theme Roller theme file").format(file=Path(src).name))
        return json.loads(z.read("theme.json")), names


def _short(name: str) -> str:
    return name[:MAX_NAME].rstrip() if len(name) > MAX_NAME else name


def _copy_name(name: str) -> str:
    existing = {n for n, _f, _b in list_themes()}
    final, i = name, 2
    while final in existing or final == CUSTOM:
        final = f"{name} ({i})"
        i += 1
    return final


def name_clash(src: Path) -> tuple[str, str | None, str]:
    """Before importing: (the theme's name, whose theme already has it, the
    name a kept copy would get). Whose: None (no clash), "yours" (one of your
    themes: it can be replaced) or "builtin" (built-in, or Custom: it can't)."""
    doc, _names = _read_xltheme(src)
    name = _short(doc["name"])
    if name == CUSTOM:
        return name, "builtin", _copy_name(name)
    for n, _f, builtin in list_themes():
        if n == name:
            return name, "builtin" if builtin else "yours", _copy_name(name)
    return name, None, name


def import_file(src: Path, clash: str = "keep") -> tuple[str, list[str]]:
    """Install a .xltheme: its style (if included) and the theme. Returns the
    theme's name and plain-language notes (a newer format, renamed name...).

    clash: what to do when you already have a theme by that name (the app asks,
    name_clash()): "keep" both (the new one as "Name (2)"), or "replace" yours,
    and its style with the one in the file, so an updated theme brings its
    updated style (xl_cheese: an import kept the old style). A built-in theme
    is never replaced: both are kept."""
    notes: list[str] = []
    doc, names = _read_xltheme(src)
    if doc.get("format", 1) > FORMAT:
        notes.append(_("This theme was made with a newer Theme Roller ({version}). Some of it may "
                       "not show as intended; updating Theme Roller is recommended.").format(
            version=doc.get("tool_version", "?")))
    name = _short(doc["name"])
    if name != doc["name"]:
        notes.append(_("The theme's name was longer than {count} characters: shortened to “{theme}”.")
                     .format(count=MAX_NAME, theme=name))
    _given, whose, copy_name = name_clash(src)
    replacing = whose == "yours" and clash == "replace"
    style_name = doc["settings"].get("style", {}).get("name")
    if doc.get("style_included") and style_name:
        target = paths.style_dirs()[0] / slug(style_name)
        if target.exists() and not replacing:
            notes.append(_("You already have a style folder “{folder}”: kept yours, so the theme "
                           "uses your copy of that style.").format(folder=target.name))
        else:
            with zipfile.ZipFile(src) as z:
                files = {}
                for n in names:
                    if n.startswith("style/") and not n.endswith("/"):
                        rel = Path(n).relative_to("style")
                        if ".." in rel.parts or rel.is_absolute():
                            raise ThemeError(_("the theme file contains an unsafe path"))
                        files[rel] = z.read(n)
            if files:
                if target.exists():
                    shutil.rmtree(target)          # replacing: the file's style, whole
                for rel, data in files.items():
                    out = target / rel
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(data)
    if replacing:
        final = name
        f, _builtin = find(name)
    else:
        final = copy_name if whose else name
        if final != name:
            notes.append(_("A theme called “{theme}” already exists: imported as “{copy}”.").format(
                theme=name, copy=final))
        # a file name of its own: two names can share one (xl-GummyGruv and
        # "Xl Gummygruv"), and the import mustn't write over the other theme
        f = user_dir() / f"{slug(final)}.json"
        i = 2
        while f.exists():
            f = user_dir() / f"{slug(final)}-{i}.json"
            i += 1
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({**doc, "name": final}, indent=2) + "\n", encoding="utf-8")
    try:
        styles.find(style_name, paths.style_dirs())
    except styles.StyleError:
        notes.append(f"The style '{style_name}' isn't installed, so this theme can't be used until it is.")
    return final, notes
