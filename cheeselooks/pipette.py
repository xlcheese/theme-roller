"""xl-Pipette, the colour picker, for the colour swatches (xl_cheese).

When xl-Pipette is installed (a Recommends: it's in the xl-apps PPA, not in
Mint's own archive), a swatch opens it instead of GTK's colour editor:

    xl-pipette --helper --color #rrggbb --title "Panel & Menu: Background" --live

Helper mode is the colour area, the palettes and Recent, with Cancel and
Select. --live prints the colour after each change (one "#rrggbb" a line, at
most every 50 ms), so the preview follows as you pick; the last line is the
colour chosen. Exit status 0: chosen; 1: cancelled (the caller goes back to
what it had); anything else: it couldn't start, and the caller falls back to
GTK's editor. Without xl-Pipette nothing changes: GTK's editor and the
eyedropper buttons beside the swatches (eyedropper.py).
"""

from __future__ import annotations

import re
import shutil
from typing import Callable

from gi.repository import Gio, GLib

COMMAND = "xl-pipette"
PPA = "https://launchpad.net/~xl-cheese/+archive/ubuntu/xl-apps"
_HEX = re.compile(r"#[0-9a-fA-F]{6}")


PPA_NAME = "ppa:xl-cheese/xl-apps"
SOURCES = "/etc/apt/sources.list.d"


def ppa_added(sources: str = SOURCES) -> bool:
    """The xl-apps PPA is already in apt's sources (Theme Roller came from it,
    without its Recommends)."""
    import os
    try:
        return any("xl-cheese" in name and "xl-apps" in name for name in os.listdir(sources))
    except OSError:
        return False


def install_command(sources: str = SOURCES) -> str:
    """What to paste into a terminal to install xl-Pipette."""
    if ppa_added(sources):
        return "sudo apt update && sudo apt install xl-pipette"
    return f"sudo add-apt-repository {PPA_NAME} && sudo apt update && sudo apt install xl-pipette"


def available() -> bool:
    return shutil.which(COMMAND) is not None


def command(color: str, title: str) -> list[str]:
    return [COMMAND, "--helper", "--color", color, "--title", title, "--live"]


class Session:
    """One xl-Pipette window: live(hex) after each change, then done(hex) when
    a colour is chosen, done(None) when cancelled, or failed() when it didn't
    run (so the caller can open GTK's editor instead)."""

    def __init__(self, color: str, title: str, live: Callable[[str], None],
                 done: Callable[[str | None], None], failed: Callable[[], None]):
        self.live, self.done, self.failed = live, done, failed
        self.last: str | None = None
        self.running = True
        try:
            self.proc = Gio.Subprocess.new(command(color, title), Gio.SubprocessFlags.STDOUT_PIPE)
        except GLib.Error:
            self.running = False
            GLib.idle_add(self._failed)
            return
        self.out = Gio.DataInputStream.new(self.proc.get_stdout_pipe())
        self.out.read_line_async(GLib.PRIORITY_DEFAULT, None, self._line)

    def _failed(self) -> bool:
        self.failed()
        return False

    def _line(self, stream: Gio.DataInputStream, result: Gio.AsyncResult) -> None:
        try:
            line, _length = stream.read_line_finish_utf8(result)
        except GLib.Error:
            line = None
        if line is None:                       # end of output: the window closed
            self.proc.wait_async(None, self._exited)
            return
        m = _HEX.fullmatch(line.strip())
        if m:
            self.last = m.group(0).upper()
            self.live(self.last)
        stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self._line)

    def _exited(self, proc: Gio.Subprocess, result: Gio.AsyncResult) -> None:
        try:
            proc.wait_finish(result)
        except GLib.Error:
            pass
        self.running = False
        status = proc.get_exit_status() if proc.get_if_exited() else -1
        if status == 0 and self.last:
            self.done(self.last)
        elif status == 1:
            self.done(None)
        elif self.last is None:
            self.failed()                      # it never got going: GTK's editor instead
        else:
            self.done(None)
