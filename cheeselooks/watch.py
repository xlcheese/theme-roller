"""The theme watcher (always on since 22 Nov; there is no switch for it).

Some of what Apply writes lives outside the theme folder and applies whatever
theme is selected: the colour block (and full styling) in
~/.config/gtk-4.0/gtk.css, the Qt colours, the text editors' scheme. Pick
Mint-Y in Mint's Themes settings and GTK 4, Flatpak, Qt and editor apps would
keep xl-Cheeselooks' colours. So a small process started at login waits for
the GTK theme setting to change (gsettings monitor, or xfconf-query's on XFCE:
no CPU while it waits):

  away from xl-Cheeselooks   our extra files are taken out of the apps
                             (set_aside: GTK 4 block, Qt, editors; yours
                             put back, as switching each off does)
  back to xl-Cheeselooks     they're written again from your settings

A change is acted on only once it has settled (Apply's own reload switches the
theme away and back in under a second), and never while Apply is running.
Flatpak access and the GNOME accent are left as they are: harmless with any
theme.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import editor, gtk4, paths, qt, reload, tokens, velocitty

SCHEMA, KEY = reload.GTK_THEME_KEY      # Cinnamon's, MATE's or XFCE's GTK theme
SETTLE = 2.0                  # seconds a change must last before we act on it
AUTOSTART_NAME = "theme-roller-watch.desktop"
WATCH_PATTERN = "(theme-roller|cheeselooks) watch"   # the old name too, started before the rename


def is_ours(theme: str | None) -> bool:
    """Our theme, or the short-lived name Apply reloads through."""
    names = (tokens.THEME_NAME,) + tokens.OLD_THEME_NAMES
    return bool(theme) and theme in names + tuple(f".{n}-reloading" for n in names)


def id_file() -> Path:
    """Which Theme Roller the running watcher is: see identity()."""
    return paths.config_dir() / "watcher-id"


def identity() -> str:
    """This Theme Roller: its version and where its code is. A watcher of
    another (an older package's, from before the theme was called Theme-Roller)
    took our colors out after every Apply: it didn't know the new name
    (xl_cheese, Mint 27 beta). Apply replaces such a watcher (enable)."""
    from . import __version__
    return f"{__version__} {tokens.THEME_NAME} {Path(__file__).resolve().parent}"


def lock_file() -> Path:
    return paths.config_dir() / "applying"


def set_aside_file() -> Path:
    return paths.config_dir() / "set-aside"


class applying:
    """While Apply runs: the watcher leaves our files alone (Apply writes them,
    and its reload switches the theme away and back)."""
    def __enter__(self):
        f = lock_file()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(str(os.getpid()), encoding="utf-8")
        if set_aside_file().exists():
            set_aside_file().unlink()        # Apply puts everything back
        return self

    def __exit__(self, *_exc):
        if lock_file().exists():
            lock_file().unlink()
        return False


# ---------------------------------------------------------------- the two actions

def set_aside() -> list[str]:
    """Take our colours out of GTK 4 / libadwaita, Qt and editor apps (yours put
    back), without changing your settings. The next Apply, or switching back
    to xl-Cheeselooks, writes them again."""
    log = []
    line = gtk4.write(paths.gtk4_css(), None)
    if line:
        log.append(line)
    gtk4.remove_assets(paths.gtk4_css())
    if qt.active():
        log += qt.disable(set_aside=True)
    if editor.active():
        log += editor.disable()
    if velocitty.active():
        log += velocitty.disable()
    f = set_aside_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("", encoding="utf-8")
    return log or ["nothing of xl-Cheeselooks' was in your apps"]


def restore() -> list[str]:
    """Write the extra files again, from your saved settings."""
    from . import cli, settings
    data = settings.load(paths.settings_file())
    style, _missing = cli.style_or_stand_in(data)
    table = tokens.build(data, style)
    log = cli._libadwaita(data, table)
    if set_aside_file().exists():
        set_aside_file().unlink()
    return log


# ---------------------------------------------------------------- the watcher

def _current() -> str | None:
    return reload.get(SCHEMA, KEY)


def _monitor_command() -> list[str]:
    """A command that prints a line each time the GTK theme setting changes."""
    from . import desktop
    if SCHEMA.startswith(desktop.XFCONF):
        return ["xfconf-query", "-c", SCHEMA[len(desktop.XFCONF):], "-p", KEY, "-m"]
    return ["gsettings", "monitor", SCHEMA, KEY]


def _act(theme: str | None) -> None:
    if theme is None or lock_file().exists():
        return                              # unreadable, or Apply is writing these itself
    if is_ours(theme):
        if set_aside_file().exists():
            restore()
    elif not set_aside_file().exists():
        set_aside()


def run() -> int:
    """Watch the GTK theme setting until logout. Returns an exit code."""
    if not paths.settings_file().exists() or off_file().exists():
        return 0           # never used Theme Roller, or took it off the desktop (the package
                           # starts this for everyone): nothing to watch; Apply starts it (enable)
    monitor = _monitor_command()
    if not reload.available() or shutil.which(monitor[0]) is None:
        print(f"{monitor[0]} not found: nothing to watch", file=sys.stderr)
        return 1
    try:
        id_file().parent.mkdir(parents=True, exist_ok=True)
        id_file().write_text(identity() + "\n", encoding="utf-8")
    except OSError:
        pass
    _act(_current())                         # a change made while we weren't running
    proc = subprocess.Popen(monitor, stdout=subprocess.PIPE, text=True)
    assert proc.stdout is not None
    for _line in proc.stdout:
        time.sleep(SETTLE)                   # let Apply's away-and-back pass
        _act(_current())
    return proc.wait()


# ---------------------------------------------------------------- start at login

def autostart_file() -> Path:
    return paths._xdg("XDG_CONFIG_HOME", paths.HOME / ".config") / "autostart" / AUTOSTART_NAME


def system_autostart_file() -> Path:
    """Installed from the package: starts the watcher for every user at login,
    and goes away when the package is removed (a file in your home folder
    would be left behind, pointing at a program that's gone)."""
    return Path(os.environ.get("THEME_ROLLER_SYSTEM_AUTOSTART", "/etc/xdg/autostart")) / AUTOSTART_NAME


def off_file() -> Path:
    """Installed, the package's entry starts the watcher for everyone; this
    marker (written by remove) keeps it off for you, until your next Apply.
    It lives with your settings, so uninstalling leaves nothing in autostart."""
    return paths.config_dir() / "watcher-off"


def command() -> list[str]:
    """How to start the watcher: the checkout's bin/theme-roller, or the installed one."""
    checkout = paths.data_dir() / "bin" / "theme-roller"
    if checkout.exists():
        return [sys.executable, str(checkout), "watch"]
    return [shutil.which("theme-roller") or "theme-roller", "watch"]


def autostart_text() -> str:
    exec_line = " ".join(f'"{c}"' if " " in c else c for c in command())
    return ("[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Theme Roller theme watcher\n"
            "Comment=Takes xl-Cheeselooks' colors out of apps when you pick another theme\n"
            f"Exec={exec_line}\n"
            "NoDisplay=true\n"
            "X-GNOME-Autostart-enabled=true\n")


def running() -> bool:
    try:
        out = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", WATCH_PATTERN],
                             capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return any(pid.strip() and int(pid) != os.getpid() for pid in out.split())


def enable() -> list[str]:
    """Start at login, and now if it isn't running yet. Installed, the
    package's own entry starts it: only a hidden or old one of yours goes."""
    f = autostart_file()
    text = autostart_text()
    log = []
    if off_file().exists():
        off_file().unlink()
    if system_autostart_file().exists():
        if f.exists():
            f.unlink()       # yours would win over the package's (a checkout's, from before)
    elif not f.exists() or f.read_text(encoding="utf-8") != text:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        log.append("the theme watcher starts at login")
    if running() and not _same_watcher():
        _stop()                  # another Theme Roller's (an older one's): ours takes over
        log.append("replaced a theme watcher from another version of Theme Roller")
    if not running():
        try:
            subprocess.Popen(command(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            log.append("theme watcher started")
        except OSError:
            pass
    return log


def _same_watcher() -> bool:
    try:
        return id_file().read_text(encoding="utf-8").strip() == identity()
    except OSError:
        return False             # watchers before 0.9.1 wrote none


def _stop() -> None:
    try:
        subprocess.run(["pkill", "-u", str(os.getuid()), "-f", WATCH_PATTERN],
                       capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        pass
    for _ in range(20):          # give it a moment to go
        if not running():
            break
        time.sleep(0.1)


def disable() -> list[str]:
    log = []
    f = autostart_file()
    if system_autostart_file().exists():
        if f.exists():
            f.unlink()
        if not off_file().exists():
            off_file().parent.mkdir(parents=True, exist_ok=True)
            off_file().write_text("", encoding="utf-8")   # the package's entry stays off for you
            log.append("the theme watcher no longer starts at login")
    elif f.exists():
        f.unlink()
        log.append("the theme watcher no longer starts at login")
    try:
        subprocess.run(["pkill", "-u", str(os.getuid()), "-f", WATCH_PATTERN],
                       capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        pass
    return log
