"""Which desktop Theme Roller is running on, and that desktop's theme settings.

Cinnamon is the desktop Theme Roller was made for. MATE (Linux Mint MATE)
reads the same theme folder (GTK 3 and 4, and Marco draws window borders
from the Metacity theme), so Apply only has to set MATE's own keys.
Anything else is treated as Cinnamon, as before.

THEME_ROLLER_DESKTOP (cinnamon / mate) overrides the detection, for tests and
for trying one desktop's behaviour on another.
"""

from __future__ import annotations

import os

CINNAMON, MATE, XFCE = "cinnamon", "mate", "xfce"

# each desktop's theme settings: (schema, key), or None where it has none
KEYS = {
    CINNAMON: {
        "gtk_theme": ("org.cinnamon.desktop.interface", "gtk-theme"),
        "icon_theme": ("org.cinnamon.desktop.interface", "icon-theme"),
        "wm_theme": ("org.cinnamon.desktop.wm.preferences", "theme"),
        "shell_theme": ("org.cinnamon.theme", "name"),
        "button_layout": ("org.cinnamon.desktop.wm.preferences", "button-layout"),
        "overlay_scrollbars": ("org.cinnamon.desktop.interface", "gtk-overlay-scrollbars"),
        "background": ("org.cinnamon.desktop.background", "picture-uri"),
    },
    MATE: {
        "gtk_theme": ("org.mate.interface", "gtk-theme"),
        "icon_theme": ("org.mate.interface", "icon-theme"),
        "wm_theme": ("org.mate.Marco.general", "theme"),
        "shell_theme": None,
        "button_layout": ("org.mate.Marco.general", "button-layout"),
        "overlay_scrollbars": ("org.mate.interface", "gtk-overlay-scrolling"),
        # a file path, not a URI
        "background": ("org.mate.background", "picture-filename"),
    },
}


def current() -> str:
    """cinnamon or mate (from XDG_CURRENT_DESKTOP, e.g. "X-Cinnamon" or "MATE");
    any other desktop counts as Cinnamon."""
    forced = os.environ.get("THEME_ROLLER_DESKTOP", "").strip().lower()
    if forced in KEYS:
        return forced
    names = [n.strip().lower() for n in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")]
    if "mate" in names:
        return MATE
    return CINNAMON


def key(name: str, desktop: str | None = None) -> tuple[str, str] | None:
    """A theme setting's (schema, key) on this desktop (or the one given)."""
    return KEYS[desktop or current()][name]


def is_cinnamon() -> bool:
    return current() == CINNAMON
