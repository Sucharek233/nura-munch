#!/usr/bin/python3
"""Turn the screen off before the phone goes to sleep.

phosh 0.59 only locks the screen when sleep starts. gnome-settings-daemon waits
for the screen to go off before it lets the phone sleep, so that takes the full
five seconds of logind's timeout. After waking up the screen is still on, and
the press of the power button that woke the phone turns it off. With a call
ringing the two then switch the screen on and off until the call ends.
"""
import logging
import os

from gi.repository import Gio, GLib

LOGIND = ("org.freedesktop.login1", "/org/freedesktop/login1",
          "org.freedesktop.login1.Manager")
SAVER = ("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver",
         "org.gnome.ScreenSaver")
# logind waits five seconds
TIMEOUT_MS = 3000

log = logging.getLogger("blank-before-sleep")


class Blanker:
    def __init__(self):
        self.system = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        self.session = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.fd = None
        self.timer = 0
        self.system.signal_subscribe(
            LOGIND[0], LOGIND[2], "PrepareForSleep", LOGIND[1], None,
            Gio.DBusSignalFlags.NONE, self.on_sleep)
        self.session.signal_subscribe(
            SAVER[0], SAVER[2], "ActiveChanged", SAVER[1], None,
            Gio.DBusSignalFlags.NONE, self.on_active)
        self.take()

    def take(self):
        if self.fd is not None:
            return
        reply, fds = self.system.call_with_unix_fd_list_sync(
            *LOGIND, "Inhibit",
            GLib.Variant("(ssss)", ("sleep", "Screen",
                                    "Turning the screen off", "delay")),
            GLib.VariantType("(h)"), Gio.DBusCallFlags.NONE, -1, None, None)
        self.fd = fds.get(reply.unpack()[0])

    def release(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def on_sleep(self, _bus, _sender, _path, _iface, _signal, args):
        if not args.unpack()[0]:
            self.take()
            return
        try:
            active = self.session.call_sync(
                *SAVER, "GetActive", None, GLib.VariantType("(b)"),
                Gio.DBusCallFlags.NO_AUTO_START, 1000, None).unpack()[0]
            if active:
                self.release()
                return
            self.timer = GLib.timeout_add(TIMEOUT_MS, self.on_timeout)
            self.session.call_sync(
                *SAVER, "SetActive", GLib.Variant("(b)", (True,)), None,
                Gio.DBusCallFlags.NO_AUTO_START, 1000, None)
        except GLib.Error as e:
            log.warning("cannot turn the screen off: %s", e.message)
            self.release()

    def on_active(self, _bus, _sender, _path, _iface, _signal, args):
        # only ours to act on while going to sleep
        if self.timer and args.unpack()[0]:
            self.release()

    def on_timeout(self):
        self.timer = 0
        log.warning("the screen did not turn off in time")
        self.release()
        return GLib.SOURCE_REMOVE


logging.basicConfig(format="%(message)s", level=logging.INFO)
blanker = Blanker()
GLib.MainLoop().run()
