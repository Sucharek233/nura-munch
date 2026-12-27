#!/usr/bin/python3
"""Turn the sound of phone calls on and off.

The audio DSP and the modem exchange the speech themselves, the kernel's
q6voice driver only has to be told when. The DSP uses the speaker and
microphone ports as they are, so keep both open during a call. Runs in the
user's session because PulseAudio does.

A Bluetooth headset is out of the DSP's reach. For that the call uses the
"proxy" ports, and callaudio-headset carries the sound from there.
"""
import glob
import json
import logging
import os
import subprocess

import gi
gi.require_version("GLibUnix", "2.0")
from gi.repository import Gio, GLib, GLibUnix

MM = "org.freedesktop.ModemManager1"
VOICE = MM + ".Modem.Voice"
CALL = MM + ".Call"
CAD = "org.mobian_project.CallAudio"
CAD_PATH = "/org/mobian_project/CallAudio"

# MMCallState: dialing, ringing out (the network's tone), active, held.
# An incoming call only gets sound once it is answered.
WITH_SOUND = (1, 2, 4, 5)
STAGE_READY, STAGE_CALL = 1, 3
PCM = ["--raw", "--rate=48000", "--channels=2", "--format=s16le",
       "--client-name=Phone call"]
RETRIES = 5

# PulseAudio's volume doesn't reach the call and the DSP ignores its own, which
# leaves the gain of the amplifiers (linear). Down to this many dB at the lowest
# step of the slider.
AMP_GAIN = 182
RANGE_DB = 30
# The loudspeakers distort at full level, there is no speaker protection
SPEAKER_DB = -5
CARD = "alsa_output.platform-sound."
MIC = "alsa_input.platform-sound."

# the kernel driver's parameters: port and channels of speaker and microphone
PORTS = {"rx_port": 0x1004, "tx_port": 0xb037, "rx_channels": 2,
         "tx_channels": 1}
PROXY_PORTS = {"rx_port": 0x2000, "tx_port": 0x2001, "rx_channels": 1,
               "tx_channels": 1}
PARAMETERS = "/sys/module/q6voice/parameters/"
PROXY = "/dev/q6afe-proxy"
HEADSET = os.path.join(os.path.dirname(os.path.realpath(__file__)),
                       "callaudio-headset")
HEADSET_PROFILES = ("handsfree_head_unit", "headset_head_unit")
MUSIC_PROFILE = "a2dp_sink"

log = logging.getLogger("callaudio")


class CallAudio:
    def __init__(self):
        self.calls = {}         # path: state
        self.streams = []
        self.watch = None
        self.gain = None
        self.bottom = True
        self.mono_mic = False   # for the call
        # an earlier run may not have got to it
        self.set_gain(AMP_GAIN)
        self.control("TX_AIF1_CAP Mixer DEC1", 1)
        self.on = False
        self.muted = False
        self.speaker = False
        self.route = None       # the headset's card and profile, or None
        self.headsets = set()   # cards whose profile we changed
        self.checking = 0
        self.retry = 0
        self.tries = 0

        self.system = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        self.session = Gio.bus_get_sync(Gio.BusType.SESSION)
        none = Gio.DBusSignalFlags.NONE
        for iface, member in ((VOICE, "CallAdded"), (VOICE, "CallDeleted"),
                              (CALL, "StateChanged")):
            self.system.signal_subscribe(MM, iface, member, None, None, none,
                                         self.on_signal)
        Gio.bus_watch_name_on_connection(
            self.system, MM, Gio.BusNameWatcherFlags.NONE,
            lambda *_: self.find_calls(), lambda *_: self.modem_gone())
        self.session.signal_subscribe(
            CAD, "org.freedesktop.DBus.Properties", "PropertiesChanged",
            CAD_PATH, None, none, self.on_callaudiod)

    # ModemManager

    def get(self, path, iface, prop):
        return self.system.call_sync(
            MM, path, "org.freedesktop.DBus.Properties", "Get",
            GLib.Variant("(ss)", (iface, prop)), None,
            Gio.DBusCallFlags.NO_AUTO_START, 5000, None).unpack()[0]

    def add_call(self, path):
        try:
            self.calls[path] = self.get(path, CALL, "State")
        except GLib.Error as e:
            log.warning("no state of a call: %s", e.message)

    def find_calls(self):
        """there may be a call already when we start"""
        try:
            objects = self.system.call_sync(
                MM, "/org/freedesktop/ModemManager1",
                "org.freedesktop.DBus.ObjectManager", "GetManagedObjects",
                None, None, Gio.DBusCallFlags.NO_AUTO_START, 5000,
                None).unpack()[0]
        except GLib.Error as e:
            log.warning("no modems: %s", e.message)
            return
        self.calls = {}
        for ifaces in objects.values():
            for path in ifaces.get(VOICE, {}).get("Calls", []):
                self.add_call(path)
        self.update()

    def modem_gone(self):
        self.calls = {}
        self.update()

    def on_signal(self, _con, _sender, path, _iface, member, args):
        args = args.unpack()
        if member == "CallAdded":
            self.add_call(args[0])
        elif member == "CallDeleted":
            self.calls.pop(args[0], None)
        else:
            self.calls[path] = args[1]
        self.update()

    # callaudiod: the mute button only reaches PulseAudio's side of the mic, and
    # the speaker button only the phone's own card

    def on_callaudiod(self, _con, _sender, _path, _iface, _signal, args):
        changed = args.unpack()[1]
        if "MicState" in changed:
            self.muted = changed["MicState"] == 0
            if self.on:
                self.write("mute", int(self.muted))
        if "SpeakerState" in changed:
            self.speaker = changed["SpeakerState"] == 1
            self.check_route()

    # Bluetooth headsets

    def pactl(self, *args):
        try:
            return subprocess.run(["pactl", *args], check=True, timeout=5,
                                  stdout=subprocess.PIPE).stdout
        except (OSError, subprocess.SubprocessError) as e:
            log.error("pactl %s: %s", args[0], e)
            return b""

    def find_headset(self):
        """card and profile of a headset that can take calls"""
        try:
            for card in json.loads(self.pactl("-f", "json", "list", "cards")):
                if not card["name"].startswith("bluez_card."):
                    continue
                for profile in HEADSET_PROFILES:
                    if card["profiles"].get(profile, {}).get("available"):
                        return card["name"], profile
        except (ValueError, KeyError):
            pass
        return None

    def check_route(self):
        """follow the speaker button, and headsets that come and go"""
        self.checking = 0
        if self.wanted() and self.tries:
            headset = self.find_headset() if os.path.exists(PROXY) else None
            if (None if self.speaker else headset) != self.route or \
                    not self.streams_alive():
                self.halt()
                self.start()
        return False

    def choose_route(self):
        headset = self.find_headset() if os.path.exists(PROXY) else None
        self.route = None if self.speaker else headset
        if headset:
            # Turned off while the phone's own speaker is in use, PulseAudio
            # would play the call there otherwise
            card, profile = headset
            self.headsets.add(card)
            self.pactl("set-card-profile", card,
                       profile if self.route else "off")
            if self.route:
                # the volume buttons change the default output
                self.set_default_sink(card, profile)
        ports = PROXY_PORTS if self.route else PORTS
        try:
            for name, value in ports.items():
                with open(PARAMETERS + name, "w") as f:
                    f.write(str(value))
        except OSError as e:
            log.error("%s", e)
        log.info("the call is on %s", "the headset" if self.route
                 else "the phone")

    def set_default_sink(self, card, profile):
        self.pactl("set-default-sink", "%s.%s" % (
            card.replace("bluez_card", "bluez_sink"), profile))

    def restore_headsets(self):
        """back to music, and the sound back to them"""
        for card in self.headsets:
            if self.pactl("list", "short", "cards").find(card.encode()) < 0:
                continue
            self.pactl("set-card-profile", card, MUSIC_PROFILE)
            self.set_default_sink(card, MUSIC_PROFILE)
        self.headsets = set()

    # the sound

    def write(self, name, value):
        paths = glob.glob("/sys/bus/platform/drivers/q6voice/*voice*/" + name)
        try:
            if not paths:
                raise OSError("the kernel has no call audio")
            with open(paths[0], "w") as f:
                f.write(str(value))
            return True
        except OSError as e:
            log.error("%s %s: %s", name, value, e)
            return False

    def set_volume(self):
        """what the volume slider of the output in use says"""
        try:
            sinks = json.loads(subprocess.run(
                ["pactl", "-f", "json", "list", "sinks"], check=True,
                timeout=5, stdout=subprocess.PIPE).stdout)
            sink = next(s for s in sinks if s["name"].startswith(CARD))
            level = max(c["value"] for c in sink["volume"].values()) / 65536
        except (OSError, subprocess.SubprocessError, ValueError, KeyError,
                StopIteration) as e:
            # gone for a moment while the output changes
            log.debug("no volume: %r", e)
            return
        speaker = "Speaker" in sink["name"]
        if sink["mute"] or level <= 0:
            gain = 0
        else:
            db = RANGE_DB * (min(level, 1) - 1)
            if speaker:
                db += SPEAKER_DB
            gain = max(1, round(AMP_GAIN * 10 ** (db / 20)))
        self.set_gain(gain)
        if speaker:
            self.set_bottom(gain > 0)
        else:
            # the profile of the earpiece has it off, and turns it on again
            self.bottom = True

    def set_gain(self, gain):
        if gain != self.gain and all(
                [self.control(f"{amp} Speaker Amp Gain", gain)
                 for amp in ("Top", "Bottom")]):
            self.gain = gain

    def set_bottom(self, on):
        """the lowest gain can still be heard from the bottom speaker"""
        if on != self.bottom and self.control("Bottom Speaker Speaker Switch",
                                              int(on)):
            self.bottom = on

    def control(self, name, value):
        try:
            subprocess.run(["amixer", "-q", "-c", "0", "cset",
                            "name=" + name, str(value)], check=True, timeout=5)
            return True
        except (OSError, subprocess.SubprocessError) as e:
            log.error("%s %s: %s", name, value, e)
            return False

    def set_stereo_mic(self, allowed):
        """Calls get one microphone, the DSP needs a mono port. The stereo
        microphone is reduced to the bottom one. The port takes its number of
        channels when it opens, so close it for the change."""
        mics = []
        try:
            out = subprocess.run(["amixer", "-c", "0", "cget",
                                  "name=TX SMIC MUX1"], check=True, timeout=5,
                                 stdout=subprocess.PIPE, text=True).stdout
            stereo = ": values=0" not in out
            if stereo:
                out = subprocess.run(["pactl", "list", "short", "sources"],
                                     check=True, timeout=5,
                                     stdout=subprocess.PIPE, text=True).stdout
                mics = [name for name in out.split() if name.startswith(MIC)]
        except (OSError, subprocess.SubprocessError) as e:
            log.error("microphone: %s", e)
            stereo = False
        self.suspend(mics, 1)
        self.control("TX_AIF1_CAP Mixer DEC1", int(allowed))
        if stereo:
            self.control("TX SMIC MUX0", "ADC3" if allowed else "ADC0")
        self.suspend(mics, 0)
        self.mono_mic = not allowed

    def suspend(self, sources, on):
        for name in sources:
            try:
                subprocess.run(["pactl", "suspend-source", name, str(on)],
                               check=True, timeout=5)
            except (OSError, subprocess.SubprocessError) as e:
                log.error("microphone: %s", e)

    def watch_volume(self):
        self.watch = subprocess.Popen(["pactl", "subscribe"],
                                      env={**os.environ, "LC_ALL": "C"},
                                      stdout=subprocess.PIPE)
        fd = self.watch.stdout.fileno()
        os.set_blocking(fd, False)
        GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT,
                          GLib.IOCondition.IN | GLib.IOCondition.HUP,
                          self.on_pulse, self.watch)

    def on_pulse(self, fd, condition, watch):
        if watch is not self.watch:
            return False
        try:
            events = os.read(fd, 65536)
        except BlockingIOError:
            return True
        if not events:
            return False
        if b" on sink #" in events and not self.route:
            self.set_volume()
        if b" on card #" in events and not self.checking:
            # not at once: a headset takes a moment to be complete
            self.checking = GLib.timeout_add(700, self.check_route)
        return True

    def open_streams(self):
        if self.route:
            self.streams.append(subprocess.Popen([HEADSET, self.route[0]]))
            return
        for cmd, out in (("pacat", None), ("parec", subprocess.DEVNULL)):
            self.streams.append(subprocess.Popen(
                [cmd, *PCM, "--stream-name=" + cmd] +
                (["/dev/zero"] if cmd == "pacat" else []), stdout=out))

    def close_streams(self):
        for p in self.streams + ([self.watch] if self.watch else []):
            p.terminate()
            p.wait()
        self.streams = []
        self.watch = None

    def streams_alive(self):
        return self.streams and all(p.poll() is None for p in self.streams)

    def start(self):
        self.retry = 0
        if self.on:
            return False
        if not self.streams_alive():
            self.close_streams()
            self.choose_route()
            if not self.route and not self.mono_mic:
                self.set_stereo_mic(False)
            self.open_streams()
            self.watch_volume()
        self.tries += 1
        # the ports take a moment to run, the DSP refuses until then
        GLib.timeout_add(400, self.start_dsp)
        return False

    def start_dsp(self):
        if not self.wanted() or self.on:
            return False
        if not self.route:
            self.set_volume()
        if self.write("stage", STAGE_CALL):
            log.info("call audio on")
            self.on = True
            if self.muted:
                self.write("mute", 1)
        elif self.tries < RETRIES:
            self.write("stage", STAGE_READY)
            self.retry = GLib.timeout_add(1000, self.start)
        return False

    def halt(self):
        if self.retry:
            GLib.source_remove(self.retry)
            self.retry = 0
        self.tries = 0
        if self.on:
            self.write("stage", STAGE_READY)
            log.info("call audio off")
            self.on = False
        self.close_streams()

    def stop(self):
        self.halt()
        if self.checking:
            GLib.source_remove(self.checking)
            self.checking = 0
        self.restore_headsets()
        if self.mono_mic:
            self.set_stereo_mic(True)
        self.set_gain(AMP_GAIN)
        self.set_bottom(True)

    def wanted(self):
        return any(s in WITH_SOUND for s in self.calls.values())

    def update(self):
        if not self.wanted():
            self.stop()
        elif not self.on and not self.tries:
            self.start()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    audio = CallAudio()
    loop = GLib.MainLoop()
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, 15, loop.quit)
    try:
        loop.run()
    finally:
        audio.stop()
