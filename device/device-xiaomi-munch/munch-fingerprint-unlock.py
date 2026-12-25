#!/usr/bin/python3
"""Unlock phosh with the fingerprint sensor.

phosh 0.59 only knows the PIN. While its lock screen is showing, this asks
fprintd to check fingers and unlocks the session through logind on a match.
The PIN has to be entered once after a boot, on the login screen or the lock
screen, and again after MAX_WRONG fingers that didn't match.
"""
import logging
import os
import pathlib

from gi.repository import Gio, GLib

LOGIN = "org.freedesktop.login1"
SESSION = LOGIN + ".Session"
PROPS = "org.freedesktop.DBus.Properties"
SAVER = ("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver",
         "org.gnome.ScreenSaver")
FPRINT = "net.reactivated.Fprint"
DEVICE = FPRINT + ".Device"
KEYRING = ("org.freedesktop.secrets",
           "/org/freedesktop/secrets/collection/login")
MAX_WRONG = 5
MAX_ERRORS = 5
RETRY_MS = 1000
# opening the sensor takes about a second
TIMEOUT_MS = 15000

log = logging.getLogger("fingerprint-unlock")


class Unlocker:
    def __init__(self):
        self.system = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        self.session = Gio.bus_get_sync(Gio.BusType.SESSION)
        # in /run, so it is gone after a reboot
        self.pin_seen = pathlib.Path(
            os.environ["XDG_RUNTIME_DIR"], "munch-pin-entered")
        self.device = None      # object path while claimed
        self.sub = 0
        self.timer = 0
        self.wrong = 0
        self.errors = 0
        self.unlocking = False
        self.path = self.find_session()
        self.locked = self.get(LOGIN, self.path, SESSION, "LockedHint")
        self.blank = self.is_blank()

        self.system.signal_subscribe(
            LOGIN, PROPS, "PropertiesChanged", self.path, None,
            Gio.DBusSignalFlags.NONE, self.on_session)
        self.session.signal_subscribe(
            SAVER[0], SAVER[2], "ActiveChanged", SAVER[1], None,
            Gio.DBusSignalFlags.NONE, self.on_blank)
        self.system.signal_subscribe(
            "org.freedesktop.DBus", "org.freedesktop.DBus",
            "NameOwnerChanged", "/org/freedesktop/DBus", FPRINT,
            Gio.DBusSignalFlags.NONE, self.on_fprintd)
        self.update()

    def call(self, name, path, iface, method, args=None):
        reply = self.system.call_sync(
            name, path, iface, method, args, None, Gio.DBusCallFlags.NONE,
            TIMEOUT_MS, None)
        return reply.unpack()

    def get(self, name, path, iface, prop):
        return self.call(name, path, PROPS, "Get",
                         GLib.Variant("(ss)", (iface, prop)))[0]

    def find_session(self):
        user = self.call(LOGIN, "/org/freedesktop/login1", LOGIN + ".Manager",
                         "GetUser", GLib.Variant("(u)", (os.getuid(),)))[0]
        return self.get(LOGIN, user, LOGIN + ".User", "Display")[1]

    def pin_entered(self):
        if self.pin_seen.exists():
            return True
        # typing the PIN on the login screen opens the keyring, logging in
        # automatically does not
        try:
            locked = self.session.call_sync(
                *KEYRING, PROPS, "Get",
                GLib.Variant("(ss)", ("org.freedesktop.Secret.Collection",
                                      "Locked")),
                None, Gio.DBusCallFlags.NONE, 2000, None).unpack()[0]
        except GLib.Error as e:
            log.info("cannot check the keyring: %s", e.message)
            return False
        if not locked:
            self.pin_seen.touch()
        return not locked

    def is_blank(self):
        try:
            return self.session.call_sync(
                *SAVER, "GetActive", None, None,
                Gio.DBusCallFlags.NO_AUTO_START, 1000, None).unpack()[0]
        except GLib.Error:
            return False

    def on_session(self, _bus, _sender, _path, _iface, _signal, args):
        _iface, changed, stale = args.unpack()
        if "LockedHint" in changed:
            locked = changed["LockedHint"]
        elif "LockedHint" in stale:
            locked = self.get(LOGIN, self.path, SESSION, "LockedHint")
        else:
            return
        if self.locked and not locked:
            self.wrong = 0
            if not self.unlocking:
                self.pin_seen.touch()
        self.unlocking = False
        self.locked = locked
        self.errors = 0
        self.update()

    def on_blank(self, _bus, _sender, _path, _iface, _signal, args):
        self.blank = args.unpack()[0]
        self.errors = 0
        self.update()

    def on_fprintd(self, _bus, _sender, _path, _iface, _signal, args):
        if self.device and not args.unpack()[2]:
            self.forget()
            self.retry()

    def update(self):
        want = (self.locked and not self.blank
                and self.wrong < MAX_WRONG and self.errors < MAX_ERRORS
                and self.pin_entered())
        if want and not self.device and not self.timer:
            self.start()
        elif not want:
            self.stop()

    def start(self):
        path = None
        try:
            path = self.call(FPRINT, "/net/reactivated/Fprint/Manager",
                             FPRINT + ".Manager", "GetDefaultDevice")[0]
            self.call(FPRINT, path, DEVICE, "ListEnrolledFingers",
                      GLib.Variant("(s)", ("",)))
            self.call(FPRINT, path, DEVICE, "Claim",
                      GLib.Variant("(s)", ("",)))
            self.device = path
            self.sub = self.system.signal_subscribe(
                FPRINT, DEVICE, "VerifyStatus", path, None,
                Gio.DBusSignalFlags.NONE, self.on_result)
            self.verify()
        except GLib.Error as e:
            name = Gio.DBusError.get_remote_error(e) or ""
            self.stop()
            if name.endswith((".NoEnrolledPrints", ".NoSuchDevice")):
                return
            log.warning("cannot use the sensor: %s", e.message)
            self.retry()

    def verify(self):
        self.call(FPRINT, self.device, DEVICE, "VerifyStart",
                  GLib.Variant("(s)", ("any",)))

    def retry(self):
        self.errors += 1
        if not self.timer:
            self.timer = GLib.timeout_add(RETRY_MS, self.on_retry)

    def on_retry(self):
        self.timer = 0
        self.update()
        return GLib.SOURCE_REMOVE

    def on_result(self, _bus, _sender, _path, _iface, _signal, args):
        result, done = args.unpack()
        if not self.device or not done:
            return
        if result == "verify-match":
            # the PIN may have been faster, or the screen went off
            if self.locked and not self.blank:
                self.unlocking = True
                try:
                    self.call(LOGIN, self.path, SESSION, "Unlock")
                except GLib.Error as e:
                    self.unlocking = False
                    log.warning("cannot unlock: %s", e.message)
            self.stop()
            return
        try:
            self.call(FPRINT, self.device, DEVICE, "VerifyStop")
        except GLib.Error:
            pass
        if result == "verify-no-match":
            self.wrong += 1
            self.buzz()
            if self.wrong >= MAX_WRONG:
                log.info("too many wrong fingers, waiting for the PIN")
                self.stop()
                return
            try:
                self.verify()
                return
            except GLib.Error as e:
                log.warning("cannot check again: %s", e.message)
        # also ends up here when nobody touched the sensor for a while
        self.stop()
        if result == "verify-no-match":
            self.retry()
        else:
            self.timer = GLib.timeout_add(RETRY_MS, self.on_retry)

    def buzz(self):
        self.session.call(
            "org.sigxcpu.Feedback", "/org/sigxcpu/Feedback",
            "org.sigxcpu.Feedback.Haptic", "Vibrate",
            GLib.Variant("(sa(du))", ("munch-fingerprint-unlock",
                                      [(1.0, 60), (0.0, 80), (1.0, 60)])),
            None, Gio.DBusCallFlags.NONE, 1000, None, None)

    def forget(self):
        if self.sub:
            self.system.signal_unsubscribe(self.sub)
            self.sub = 0
        self.device = None

    def stop(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        device = self.device
        self.forget()
        if device:
            for method in ("VerifyStop", "Release"):
                try:
                    self.call(FPRINT, device, DEVICE, method)
                except GLib.Error:
                    pass


logging.basicConfig(format="%(message)s", level=logging.INFO)
unlocker = Unlocker()
GLib.MainLoop().run()
