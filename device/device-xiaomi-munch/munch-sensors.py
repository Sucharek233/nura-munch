#!/usr/bin/env python3
"""Show live values of the motion sensors, straight from the sensor DSP.

iio-sensor-proxy only passes on the orientation, not the values behind it.
"""

import argparse
import ctypes as C
import json
import os
import signal
import sys
import time

from gi.repository import GLib, GLibUnix

# name: (name in libssc, fields, unit)
SENSORS = {
    "accel": ("accelerometer", "xyz", "m/s²"),
    "gyro": ("gyroscope", "xyz", "rad/s"),
    "mag": ("magnetometer", "xyz", "µT"),
    "compass": ("compass", ("heading",), "°"),
    "light": ("light", ("level",), "lux"),
}
DEFAULT = ["accel", "gyro", "mag"]

LOG_WARNING = 1 << 4


class GError(C.Structure):
    _fields_ = [("domain", C.c_uint32), ("code", C.c_int), ("message", C.c_char_p)]


GErrorP = C.POINTER(GError)
LogFunc = C.CFUNCTYPE(None, C.c_char_p, C.c_int, C.c_char_p, C.c_void_p)

glib = C.CDLL("libglib-2.0.so.0")
gobject = C.CDLL("libgobject-2.0.so.0")


@LogFunc
def on_warning(domain, level, message, data):
    # libssc says this for every sensor, and it's fine
    if message and b"Mount matrix" not in message:
        print(message.decode(errors="replace"), file=sys.stderr)


class Sensor:
    def __init__(self, lib, name, callback):
        self.name = name
        self.ssc, self.fields, self.unit = SENSORS[name]
        self.lib = lib
        self.obj = None

        new = getattr(lib, f"ssc_sensor_{self.ssc}_new_sync")
        new.restype = C.c_void_p
        new.argtypes = [C.c_void_p, C.POINTER(GErrorP)]
        err = GErrorP()
        obj = new(None, C.byref(err))
        if not obj:
            raise RuntimeError(self.reason(err))

        floats = [C.c_float] * len(self.fields)
        handler = C.CFUNCTYPE(None, C.c_void_p, *floats, C.c_void_p)
        # kept in self: the library calls it as long as the sensor is open
        self.handler = handler(lambda obj, *args: callback(self, args[:-1]))
        gobject.g_signal_connect_data(
            C.c_void_p(obj), b"measurement", self.handler, None, None, 0)
        self.call("open", obj)
        self.obj = obj

    @staticmethod
    def reason(err):
        return err.contents.message.decode(errors="replace") if err else "unknown error"

    def call(self, what, obj):
        func = getattr(self.lib, f"ssc_sensor_{self.ssc}_{what}_sync")
        func.argtypes = [C.c_void_p, C.c_void_p, C.POINTER(GErrorP)]
        err = GErrorP()
        if not func(obj, None, C.byref(err)):
            raise RuntimeError(self.reason(err))

    def close(self):
        if self.obj:
            obj, self.obj = self.obj, None
            self.call("close", obj)


class Output:
    def __init__(self, args, names):
        self.args = args
        self.names = names
        self.live = args.format == "text" and sys.stdout.isatty()
        self.last = {}
        self.count = dict.fromkeys(names, 0)
        self.drawn = False
        if args.format == "csv":
            print("time,sensor,x,y,z", flush=True)

    def text(self, sensor, values):
        shown = "  ".join(
            f"{f} {v:+9.3f}" if len(values) > 1 else f"{v:11.1f}"
            for f, v in zip(sensor.fields, values))
        return f"{sensor.name:8}{shown}  {sensor.unit}"

    def add(self, sensor, values):
        """Take one measurement. True if that sensor has shown enough."""
        limit = self.args.count
        if limit and self.count[sensor.name] >= limit:
            return
        self.count[sensor.name] += 1
        now = time.time()

        if self.args.format == "json":
            print(json.dumps({"time": round(now, 4), "sensor": sensor.name}
                             | {f: round(v, 5) for f, v in zip(sensor.fields, values)}),
                  flush=True)
        elif self.args.format == "csv":
            cells = [f"{v:.5f}" for v in values] + [""] * (3 - len(values))
            print(f"{now:.4f},{sensor.name},{','.join(cells)}", flush=True)
        elif self.live:
            self.last[sensor.name] = self.text(sensor, values)
        else:
            print(self.text(sensor, values), flush=True)

    def draw(self):
        if self.drawn:
            sys.stdout.write(f"\033[{len(self.names)}A")
        for name in self.names:
            sys.stdout.write(f"\r\033[K{self.last.get(name, f'{name:8}waiting...')}\n")
        sys.stdout.flush()
        self.drawn = True
        return True

    def done(self):
        return self.args.count and min(self.count.values()) >= self.args.count


def parse_args():
    parser = argparse.ArgumentParser(
        description="Show live values of the motion sensors. Ctrl+C stops.",
        epilog="Lying flat with the screen up, accel shows about +9.8 on z. "
               "The sensors stay on while this runs, which uses some battery.")
    parser.add_argument("sensor", nargs="*",
                        help=f"{', '.join(SENSORS)} or all (default: {' '.join(DEFAULT)})")
    parser.add_argument("-f", "--format", choices=["text", "csv", "json"], default="text",
                        help="csv and json print one line per measurement")
    parser.add_argument("-n", "--count", type=int, default=0,
                        help="stop after this many measurements of each sensor")
    parser.add_argument("-t", "--time", type=float, default=0,
                        help="stop after this many seconds")
    args = parser.parse_args()
    if args.count < 0 or args.time < 0:
        parser.error("count and time can't be negative")
    names = list(SENSORS) if "all" in args.sensor else args.sensor or DEFAULT
    for name in names:
        if name not in SENSORS:
            parser.error(f"unknown sensor '{name}', choose from: {', '.join(SENSORS)}, all")
    return args, list(dict.fromkeys(names))


def main():
    args, names = parse_args()
    glib.g_log_set_handler(None, LOG_WARNING, on_warning, None)
    gobject.g_signal_connect_data.restype = C.c_ulong

    try:
        lib = C.CDLL("libssc.so.2")
    except OSError as e:
        sys.exit(f"can't load libssc: {e}")

    loop = GLib.MainLoop()
    out = Output(args, names)
    failed = []

    def measured(sensor, values):
        # an exception can't leave a callback from C
        try:
            out.add(sensor, values)
        except BrokenPipeError:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
            loop.quit()
        if out.done():
            loop.quit()

    def stop():
        loop.quit()
        return True

    sensors = []
    for name in names:
        try:
            sensors.append(Sensor(lib, name, measured))
        except RuntimeError as e:
            print(f"{name}: {e}", file=sys.stderr)
            failed.append(name)
            out.names = [n for n in out.names if n != name]
            out.count.pop(name)
    if not sensors:
        return 1

    for sig in (signal.SIGINT, signal.SIGTERM):
        GLibUnix.signal_add(GLib.PRIORITY_HIGH, sig, stop)
    if args.time:
        GLib.timeout_add(int(args.time * 1000), stop)
    if out.live:
        GLib.timeout_add(100, out.draw)

    if not out.done():
        loop.run()
    if out.live:
        out.draw()

    for sensor in sensors:
        try:
            sensor.close()
        except RuntimeError as e:
            print(f"{sensor.name}: {e}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
