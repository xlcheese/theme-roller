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
# the whole line, for everyone: adding the PPA again is harmless, and a .deb
# from GitHub came without it (xl_cheese). ";", not "&&": apt update reports
# a failure for any broken source (a missing key, a 404 elsewhere) though our
# PPA loaded fine, and "&&" then skipped the install (xl_cheese's own computer)
# Shown and copied as three lines, each but the last ending in a backslash:
# the shell reads them as one command, so pasting can't feed the next line to
# add-apt-repository's "Press Enter to continue".
INSTALL_COMMAND = (f"sudo add-apt-repository {PPA_NAME}; \\\n"
                   "sudo apt update; \\\n"
                   "sudo apt install xl-pipette")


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
