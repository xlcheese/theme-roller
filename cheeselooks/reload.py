"""Tell Cinnamon, GTK apps and the window manager to pick up the new theme.

Rewriting files isn't enough: each part only reloads when its theme setting
changes. So for each setting that already points at our theme, switch it
away for a moment and back. That gives one short flicker.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time

from . import desktop

# (schema, key, theme to switch to briefly, folder that must exist in the theme)
def theme_keys(d: str) -> tuple[tuple[str, str, str, str], ...]:
    """The theme settings Apply reloads on desktop d: Cinnamon's shell, GTK
    and window-border themes; MATE's GTK and Marco themes; XFCE's GTK and
    xfwm4 themes (xfwm4 only once the theme has an xfwm4/ folder)."""
    wm_part = "xfwm4" if d == desktop.XFCE else "metacity-1"
    parts = (("shell_theme", "cinnamon"), ("gtk_theme", "gtk-3.0"), ("wm_theme", wm_part))
    return tuple((*desktop.key(name, d), "Mint-Y", part) for name, part in parts
                 if desktop.key(name, d) is not None)


DESKTOP = desktop.current()
THEME_KEYS = theme_keys(DESKTOP)
GTK_THEME_KEY = desktop.key("gtk_theme", DESKTOP)
ICON_KEY = desktop.key("icon_theme", DESKTOP)
WM_THEME_KEY = desktop.key("wm_theme", DESKTOP)
BACKGROUND_KEY = desktop.key("background", DESKTOP)
LAYOUT_KEY = desktop.key("button_layout", DESKTOP)
PANEL_HEIGHT_KEY = ("org.cinnamon", "panels-height")
# Mint's Themes settings: "Use overlay scroll bars" (MATE: read at login only)
OVERLAY_KEY = desktop.key("overlay_scrollbars", DESKTOP)
# Reloading switches each setting to a hidden link to our own theme and back
# (no flash of another theme). MATE's Appearance lists every theme folder it
# sees appear, links too, and kept them as broken duplicates of ours
# (xl_cheese, Mint MATE 27 beta): there, switch to Mint-Y for a moment instead.
USE_SWAP = DESKTOP == desktop.CINNAMON
# How long a setting stays switched away. An app reads the setting when it
# gets to it, not when it changed: one still busy when it's switched back
# (reloading every icon, say) sees our name, unchanged, and keeps the old
# colours (xl_cheese: Thunar on XFCE, Caja on MATE, now and then). Reproduced
# with an app frozen for 0.7s: 0.3 missed, 1.0 caught it. Where the moment
# away shows Mint-Y, a second of it; Cinnamon's hidden link shows our own.
PAUSE = 0.3 if USE_SWAP else 1.0


def available() -> bool:
    tool = "xfconf-query" if DESKTOP == desktop.XFCE else "gsettings"
    return shutil.which(tool) is not None


def _command(args: list[str]) -> str | None:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def _xfconf_type(value: str) -> str:
    """The type a new xfconf property gets from its first value."""
    if value in ("true", "false"):
        return "bool"
    return "int" if re.fullmatch(r"-?\d+", value) else "string"


def _xfconf(verb: str, channel: str, prop: str, *rest: str) -> str | None:
    """gsettings' get / set / reset for XFCE's settings (xfconf-query)."""
    base = ["xfconf-query", "-c", channel, "-p", prop]
    if verb == "get":
        return _command(base)
    if verb == "reset":                   # XFCE's own default (from /etc/xdg) comes back
        return _command(base + ["-r"])
    if verb == "set":
        value = rest[0]
        done = _command(base + ["-s", value])
        if done is None:                  # not set yet: create it
            done = _command(base + ["-n", "-t", _xfconf_type(value), "-s", value])
        return done
    return None


def _run(*args: str) -> str | None:
    """gsettings get / set / reset; xfconf for XFCE's ("xfconf:<channel>", "/prop") keys."""
    if len(args) >= 3 and args[1].startswith(desktop.XFCONF):
        return _xfconf(args[0], args[1][len(desktop.XFCONF):], *args[2:])
    return _command(["gsettings", *args])


def get(schema: str, key: str) -> str | None:
    value = _run("get", schema, key)
    if value is None:
        return None
    return value.strip("'\"")


def set_value(schema: str, key: str, value: str) -> bool:
    return _run("set", schema, key, value) is not None


# MATE: each panel (toplevel) keeps its own size, at a path of its own
MATE_PANELS_KEY = ("org.mate.panel", "toplevel-id-list")
_PANEL_PAIR = re.compile(r"'?([\w-]+):(\d+)'?")


def _mate_panel_schema(panel_id: str) -> str:
    return f"org.mate.panel.toplevel:/org/mate/panel/toplevels/{panel_id}/"


# XFCE: each panel keeps its size in xfce4-panel's /panels/panel-<n>/size
XFCE_PANEL_CHANNEL = desktop.XFCONF + "xfce4-panel"


def _xfce_panel_prop(panel_id: str) -> str:
    return f"/panels/panel-{panel_id}/size"


def _xfce_panel_ids() -> list[str]:
    props = _command(["xfconf-query", "-c", "xfce4-panel", "-l"]) or ""
    return sorted(set(re.findall(r"^/panels/panel-(\d+)/size$", props, re.M)), key=int)


def _mate_panel_ids() -> list[str]:
    return re.findall(r"'([^']+)'", _run("get", *MATE_PANELS_KEY) or "")


def panel_heights_raw() -> str | None:
    """Every panel's height as stored, in Cinnamon's panels-height form, e.g.
    "['1:40', '2:30']". On MATE the same form is made from each panel's own
    size ("['top:24', 'bottom:40']"), so the rest of the app needn't know."""
    if not available():
        return None
    if DESKTOP == desktop.CINNAMON:
        return _run("get", *PANEL_HEIGHT_KEY)
    if DESKTOP == desktop.MATE:
        pairs = []
        for panel_id in _mate_panel_ids():
            size = _run("get", _mate_panel_schema(panel_id), "size")
            if size and size.isdigit():
                pairs.append(f"'{panel_id}:{size}'")
        return "[" + ", ".join(pairs) + "]" if pairs else None
    if DESKTOP == desktop.XFCE:
        pairs = []
        for panel_id in _xfce_panel_ids():
            size = _run("get", XFCE_PANEL_CHANNEL, _xfce_panel_prop(panel_id))
            if size and size.isdigit():
                pairs.append(f"'{panel_id}:{size}'")
        return "[" + ", ".join(pairs) + "]" if pairs else None
    return None


def panel_height(default: int) -> int:
    """The first panel's height, e.g. from ['1:40']; the default when unknown."""
    m = _PANEL_PAIR.search(panel_heights_raw() or "")
    return int(m.group(2)) if m else default


def _set_heights(pairs: list[tuple[str, str]]) -> bool:
    if DESKTOP == desktop.MATE:       # mate-panel resizes each panel as its key changes
        return all([set_value(_mate_panel_schema(i), "size", h) for i, h in pairs])
    if DESKTOP == desktop.XFCE:       # and xfce4-panel as its property changes
        return all([set_value(XFCE_PANEL_CHANNEL, _xfce_panel_prop(i), h) for i, h in pairs])
    value = "[" + ", ".join(f"'{i}:{h}'" for i, h in pairs) + "]"
    return set_value(*PANEL_HEIGHT_KEY, value)


def set_panel_height(height: int, raw: str | None) -> str | None:
    """Every panel to `height` px (Cinnamon, MATE and XFCE resize them at once).
    `raw` is the current value, whose panel ids are kept. Returns a log line."""
    ids = [i for i, _h in _PANEL_PAIR.findall(raw or "")] or ["1"]
    if not _set_heights([(i, str(height)) for i in ids]):
        return None
    return f"panel height set to {height}px"


def restore_panel_heights(raw: str) -> str | None:
    pairs = _PANEL_PAIR.findall(raw)
    if not pairs or not _set_heights(pairs):
        return None
    return f"panel height put back ({raw})"


def xfce_panels_own_background() -> list[str]:
    """XFCE panels whose Background style is a colour or picture of their
    own (Panel Preferences > Appearance): they draw that over the theme's."""
    if DESKTOP != desktop.XFCE or not available():
        return []
    return [i for i in _xfce_panel_ids()
            if (_run("get", XFCE_PANEL_CHANNEL, f"/panels/panel-{i}/background-style") or "0") != "0"]


# XFCE's Whisker menu keeps its own opacity (Properties > Appearance >
# Background opacity), per menu button; it reads the change on its next open
WHISKER_DEFAULT_OPACITY = 100


def _whisker_ids() -> list[str]:
    listing = _command(["xfconf-query", "-c", "xfce4-panel", "-lv"]) or ""
    return re.findall(r"^/plugins/plugin-(\d+)\s+whiskermenu\s*$", listing, re.M)


def _whisker_prop(plugin_id: str) -> str:
    return f"/plugins/plugin-{plugin_id}/menu-opacity"


def whisker_opacities_raw() -> str | None:
    """Each Whisker menu's opacity, in the panel heights' form ("['3:100']");
    None when not on XFCE or there's no Whisker menu."""
    if DESKTOP != desktop.XFCE or not available():
        return None
    pairs = []
    for i in _whisker_ids():
        value = _run("get", XFCE_PANEL_CHANNEL, _whisker_prop(i))
        pairs.append(f"'{i}:{value if value and value.isdigit() else WHISKER_DEFAULT_OPACITY}'")
    return "[" + ", ".join(pairs) + "]" if pairs else None


def set_whisker_opacities(pairs: list[tuple[str, str]]) -> bool:
    return all([set_value(XFCE_PANEL_CHANNEL, _whisker_prop(i), v) for i, v in pairs])


# what restart_cinnamon() says when it can't: window borders wait for the next login
LOGIN_NEEDED = "window borders change at the next login (Cinnamon can't restart itself on Wayland)"


def wayland() -> bool:
    """A Wayland session (Linux Mint 27 beta's default): Cinnamon can't restart there."""
    return os.environ.get("XDG_SESSION_TYPE") == "wayland" or bool(os.environ.get("WAYLAND_DISPLAY"))


# Cinnamon's own connections to Xwayland (it, its settings services, the desktop
# icons): not apps with title bars
_OWN_X_CLIENTS = ("cinnamon", "nemo-desktop", "ibus-x11", "xdg-desktop-portal", "gnome-keyring-daemon")


def xwayland_apps() -> list[str] | None:
    """Programs connected through Xwayland now (on Wayland, the older apps whose
    title bars Cinnamon still draws, from the theme it loaded at login), by
    program name, as xlsclients lists them; Cinnamon's own left out. None if
    that can't be told (xlsclients, in x11-utils, isn't installed)."""
    if not shutil.which("xlsclients"):
        return None
    try:
        out = subprocess.run(["xlsclients"], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    apps: list[str] = []
    for line in out.stdout.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        prog = os.path.basename(parts[1])
        if prog.startswith(_OWN_X_CLIENTS) or prog.startswith("csd-") or prog in apps:
            continue
        apps.append(prog)
    return apps


def restart_cinnamon() -> str:
    """Restart Cinnamon (like Ctrl+Alt+Esc): reloads everything, including the
    window borders, which Muffin otherwise only re-reads at the next login.
    Windows stay open. X11 only: on Wayland Cinnamon still offers the command
    but can't restart (xl_cheese, Mint 27 beta), so it isn't asked."""
    if wayland():
        return LOGIN_NEEDED
    if not shutil.which("gdbus"):
        return "could not restart Cinnamon (gdbus not found): press Ctrl+Alt+Esc"
    try:
        result = subprocess.run(["gdbus", "call", "--session", "--dest", "org.Cinnamon",
                                 "--object-path", "/org/Cinnamon",
                                 "--method", "org.Cinnamon.RestartCinnamon", "false"],
                                capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "could not restart Cinnamon: press Ctrl+Alt+Esc"
    if result.returncode != 0:
        return "could not restart Cinnamon (not running, or on Wayland): press Ctrl+Alt+Esc"
    return "restarted Cinnamon so the window borders reload"


def wallpaper_value() -> str | None:
    """The desktop's wallpaper setting: a file:// URI (Cinnamon) or a path.
    XFCE keeps one per monitor and workspace; the first workspace's is used."""
    if not available():
        return None
    if BACKGROUND_KEY is not None:
        return get(*BACKGROUND_KEY)
    if DESKTOP == desktop.XFCE:
        props = _command(["xfconf-query", "-c", "xfce4-desktop", "-l"]) or ""
        found = sorted(re.findall(r"^(/backdrop/screen\d+/monitor[^/]+/workspace(\d+)/last-image)$",
                                  props, re.M), key=lambda m: int(m[1]))
        for prop, _ws in found:
            value = _run("get", desktop.XFCONF + "xfce4-desktop", prop)
            if value:
                return value
    return None


def overlay_scrollbars() -> bool | None:
    """Whether GTK apps use overlay (floating) scrollbars; None when unknown."""
    if not available() or OVERLAY_KEY is None:
        return None
    value = get(*OVERLAY_KEY)
    if value is None and DESKTOP == desktop.XFCE:
        return True                       # unset: GTK's own choice, overlay
    return None if value is None else value == "true"


def set_overlay_scrollbars(enabled: bool) -> str | None:
    """Match Mint's overlay-scrollbar switch to the Details choice. Returns a log line."""
    if not available() or overlay_scrollbars() in (None, enabled):
        return None
    set_value(*OVERLAY_KEY, "true" if enabled else "false")
    line = f"overlay scroll bars turned {'on' if enabled else 'off'} (Details > Scrollbars)"
    if DESKTOP == desktop.MATE:
        # mate-session reads the key once, at login, and hands it to every app
        # it starts (GTK_OVERLAY_SCROLLING); apps can't follow it after that
        line += ": log out and back in for apps to follow"
    return line


ADW_ACCENT_KEY = ("org.gnome.desktop.interface", "accent-color")


def set_adw_accent(name: str) -> str | None:
    """GNOME's named accent (GNOME 47+), for libadwaita apps that ignore custom CSS.
    Skipped quietly where the key doesn't exist (Mint 22 has GNOME 46 schemas)."""
    if not available():
        return None
    current = get(*ADW_ACCENT_KEY)
    if current is None or current == name:
        return None
    set_value(*ADW_ACCENT_KEY, name)
    return f"GNOME accent colour set to {name} (nearest to your accent)"


def _make_swap(theme_dir, theme_name: str):
    """A link beside the theme, under a hidden name, to switch to while
    reloading. None if it can't be made (then Mint-Y is used, as before)."""
    from pathlib import Path
    theme_dir = Path(theme_dir)
    swap = theme_dir.parent / f".{theme_name}-reloading"
    try:
        _remove_swap(swap)                # a leftover from an interrupted Apply
        if not theme_dir.is_dir():
            return None
        swap.symlink_to(theme_dir.name)   # relative: beside the theme
        return swap
    except OSError:
        return None


def _remove_swap(swap) -> None:
    try:
        if swap.is_symlink() or swap.exists():
            swap.unlink()
    except OSError:
        pass


def apply(theme_name: str, button_layout: str | None = None, activate: bool = False,
          pause: float | None = None, theme_dir=None) -> list[str]:
    """Reload (and optionally switch to) the theme. Returns what was done, for the log."""
    if not available():
        return ["gsettings not found: skipped reloading (not running on Cinnamon?)"]
    pause = PAUSE if pause is None else pause
    log = []
    if button_layout is not None and LAYOUT_KEY is not None and get(*LAYOUT_KEY) != button_layout:
        if set_value(*LAYOUT_KEY, button_layout):
            log.append(f"button layout set to {button_layout}")
    refresh_wm = False
    # Reloading means switching away and back (the same name doesn't reload).
    # Away to Mint-Y flashed Mint-Y for a moment; away to a short-lived link to
    # our own theme under another name shows the new theme throughout.
    swap = _make_swap(theme_dir, theme_name) if theme_dir is not None and USE_SWAP else None
    for schema, key, fallback, part in THEME_KEYS:
        if swap is not None:
            fallback = swap.name
        if theme_dir is not None and not (theme_dir / part).is_dir():
            log.append(f"{schema} {key}: this version of the theme has no {part}/ yet, left alone")
            continue
        current = get(schema, key)
        if current is None:
            log.append(f"{schema} {key}: not available, skipped")
            continue
        if current == theme_name:
            set_value(schema, key, fallback)
            time.sleep(pause)
            set_value(schema, key, theme_name)
            log.append(f"reloaded {schema} {key}")
            if key == "gtk-theme":
                refresh_wm = True
        elif activate:
            set_value(schema, key, theme_name)
            log.append(f"switched {schema} {key} to {theme_name}")
        else:
            log.append(f"{schema} {key} is '{current}', not {theme_name}: left alone "
                       f"(use --activate to switch)")
    if swap is not None:
        time.sleep(pause)                 # let everything settle on our own name again
        _remove_swap(swap)
    # Window border themes (ours or Mint-Y's) read their colors from the GTK
    # theme, but only when they load. Nudge the current one so it picks up the
    # new colors, unless it was already reloaded above.
    wm_schema, wm_key = WM_THEME_KEY
    current_wm = get(wm_schema, wm_key)
    # (Not xfwm4: it reloads its theme by itself when the GTK theme changes.)
    if refresh_wm and current_wm and current_wm != theme_name and DESKTOP != desktop.XFCE:
        other = "Mint-X" if current_wm != "Mint-X" else "Mint-Y"
        set_value(wm_schema, wm_key, other)
        time.sleep(pause)
        set_value(wm_schema, wm_key, current_wm)
        log.append(f"refreshed window borders ({current_wm}) so title bars pick up the new colors")
    return log
