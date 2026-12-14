"""Pick a colour from the screen, for the colour buttons.

GTK's colour editor shows its eyedropper only when it finds GNOME Shell's
screenshot service (org.gnome.Shell.Screenshot) or, in Flatpak or with
GTK_USE_PORTAL=1, the desktop portal. Cinnamon 6.4 owned the GNOME name; the
Cinnamon in Mint 27 renamed it org.cinnamon.Screenshot, and MATE never had one,
so the editor's button is gone on both. Mint won't bring the GNOME name back or
force the portal on GTK 3 (linuxmint/mint27-beta#259), so the app has its own
button beside each swatch. pick() tries, in turn:

 1. Cinnamon's service, org.cinnamon.Screenshot PickColor (X11 and Wayland);
 2. the desktop portal, org.freedesktop.portal.Screenshot PickColor
    (where its backend has one: xdg-desktop-portal-xapp on Cinnamon, GNOME's…);
 3. on X11 (MATE, XFCE): our own pick: a crosshair, and the pixel under the
    click is read from the screen. Escape or a right click cancels.

The callback gets "#rrggbb", or None when cancelled or nothing could pick.
"""

from __future__ import annotations

import secrets
from typing import Callable

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

Done = Callable[[str | None], None]

CINNAMON = ("org.cinnamon.Screenshot", "/org/cinnamon/Screenshot", "org.cinnamon.Screenshot")
PORTAL = ("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
          "org.freedesktop.portal.Screenshot")
TIMEOUT_MS = 5 * 60 * 1000          # the user takes their time picking


def to_hex(r: float, g: float, b: float) -> str:
    """(0..1, 0..1, 0..1) as "#rrggbb"."""
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02x}" for c in (r, g, b))


def _bus() -> Gio.DBusConnection | None:
    try:
        return Gio.bus_get_sync(Gio.BusType.SESSION, None)
    except GLib.Error:
        return None


def _has_name(bus: Gio.DBusConnection, name: str) -> bool:
    try:
        reply = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                              "NameHasOwner", GLib.Variant("(s)", (name,)), GLib.VariantType("(b)"),
                              Gio.DBusCallFlags.NONE, 1000, None)
        return reply.unpack()[0]
    except GLib.Error:
        return False


def _color_of(results: dict) -> str | None:
    color = results.get("color")
    return to_hex(*color) if color and len(color) == 3 else None


def _is_cancel(err: GLib.Error) -> bool:
    return err.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED) or "cancel" in err.message.lower()


def pick(widget: Gtk.Widget, done: Done) -> None:
    """Let the user pick a screen colour; done("#rrggbb") or done(None)."""
    bus = _bus()
    if bus and _has_name(bus, CINNAMON[0]):
        _cinnamon(bus, widget, done)
    elif bus:
        _portal(bus, widget, done)
    else:
        _x11(widget, done)


def _cinnamon(bus: Gio.DBusConnection, widget: Gtk.Widget, done: Done) -> None:
    def finish(conn, res):
        try:
            done(_color_of(conn.call_finish(res).unpack()[0]))
        except GLib.Error as err:
            done(None) if _is_cancel(err) else _portal(bus, widget, done)
    bus.call(*CINNAMON, "PickColor", None, GLib.VariantType("(a{sv})"),
             Gio.DBusCallFlags.NONE, TIMEOUT_MS, None, finish)


def _parent_handle(widget: Gtk.Widget) -> str:
    window = widget.get_toplevel().get_window() if widget.get_toplevel() else None
    if window is not None and hasattr(window, "get_xid"):
        return f"x11:{window.get_xid():x}"
    return ""


def _portal(bus: Gio.DBusConnection, widget: Gtk.Widget, done: Done) -> None:
    """The portal answers with a Request object; its Response signal brings the colour."""
    token = "theme_roller_" + secrets.token_hex(6)
    sender = bus.get_unique_name()[1:].replace(".", "_")
    request = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"
    sub = [0]

    def response(_conn, _sender, _path, _iface, _signal, params):
        bus.signal_unsubscribe(sub[0])
        code, results = params.unpack()
        if code == 2 and can_grab():    # 1 is cancelled; 2 is the backend failing (xdg-desktop-portal-gtk
            _x11(widget, done)          # asks GNOME Shell, absent on MATE)
        else:
            done(_color_of(results) if code == 0 else None)

    sub[0] = bus.signal_subscribe(PORTAL[0], "org.freedesktop.portal.Request", "Response", request,
                                  None, Gio.DBusSignalFlags.NONE,
                                  response)

    def called(conn, res):
        try:
            conn.call_finish(res)
        except GLib.Error:            # no portal, or its backend has no PickColor
            bus.signal_unsubscribe(sub[0])
            _x11(widget, done)

    options = {"handle_token": GLib.Variant("s", token)}
    bus.call(*PORTAL, "PickColor", GLib.Variant("(sa{sv})", (_parent_handle(widget), options)),
             GLib.VariantType("(o)"), Gio.DBusCallFlags.NONE, -1, None, called)


def can_grab() -> bool:
    display = Gdk.Display.get_default()
    return display is not None and type(display).__name__ == "X11Display"


def screen_pixel(x: int, y: int) -> str | None:
    """The colour at root-window point (x, y), X11 only."""
    root = Gdk.get_default_root_window()
    pixbuf = Gdk.pixbuf_get_from_window(root, x, y, 1, 1) if root else None
    if pixbuf is None:
        return None
    data = pixbuf.get_pixels()
    return to_hex(data[0] / 255, data[1] / 255, data[2] / 255)


def _x11(widget: Gtk.Widget, done: Done) -> None:
    """GTK 2's old way: an invisible window grabs the pointer with a crosshair."""
    if not can_grab():
        done(None)
        return
    display = Gdk.Display.get_default()
    seat = display.get_default_seat()
    invisible = Gtk.Invisible()
    invisible.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                         | Gdk.EventMask.KEY_PRESS_MASK)
    invisible.show()
    state = {"done": False}

    def end(color: str | None) -> None:
        if state["done"]:
            return
        state["done"] = True
        seat.ungrab()
        invisible.destroy()
        done(color)

    def released(_w, event):
        if event.button == 1:
            end(screen_pixel(int(event.x_root), int(event.y_root)))
        else:
            end(None)
        return True

    def key(_w, event):
        if event.keyval == Gdk.KEY_Escape:
            end(None)
        return True

    invisible.connect("button-release-event", released)
    invisible.connect("key-press-event", key)
    cursor = Gdk.Cursor.new_from_name(display, "crosshair")
    status = seat.grab(invisible.get_window(), Gdk.SeatCapabilities.ALL, False, cursor, None, None, None)
    if status != Gdk.GrabStatus.SUCCESS:
        state["done"] = True
        invisible.destroy()
        done(None)
