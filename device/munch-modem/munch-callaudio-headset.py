#!/usr/bin/python3
"""Carry the sound of a call between the audio DSP and a Bluetooth headset.

usage: callaudio-headset CARD    (bluez_card.<address>)

The kernel's q6afe-proxy driver hands out what the DSP plays and takes what the
microphone says: 48 kHz, mono, 16 bits. It is opened first, the call can only
start once its ports run. Started and stopped by munch-callaudio.
"""
import fcntl
import os
import select
import subprocess
import sys
import time

PROXY = "/dev/q6afe-proxy"
CHUNK = 960                     # 10 ms, the most it takes at once
PCM = ["--raw", "--rate=48000", "--channels=1", "--format=s16le",
       "--client-name=Phone call"]


def device(kind, prefix):
    out = subprocess.run(["pactl", "list", "short", kind], timeout=5,
                         stdout=subprocess.PIPE, text=True).stdout
    for line in out.splitlines():
        name = line.split("\t")[1]
        if name.startswith(prefix) and not name.endswith(".monitor"):
            return name
    return None


def main():
    address = sys.argv[1].partition(".")[2]
    proxy = os.open(PROXY, os.O_RDWR | os.O_NONBLOCK)

    # both appear once the headset has left music mode
    end = time.monotonic() + 5
    while True:
        sink = device("sinks", f"bluez_sink.{address}.")
        source = device("sources", f"bluez_source.{address}.")
        if sink and source:
            break
        if time.monotonic() > end:
            sys.exit("the headset has no microphone")
        time.sleep(0.1)

    play = subprocess.Popen(
        # with a role, notifications don't turn the call down
        ["pacat", *PCM, "--device=" + sink, "--latency-msec=60",
         "--property=media.role=production"],
        stdin=subprocess.PIPE)
    record = subprocess.Popen(
        ["parec", *PCM, "--device=" + source, "--latency-msec=20"],
        stdout=subprocess.PIPE)
    speech, mic = play.stdin.fileno(), record.stdout.fileno()
    # what waits in here is delay
    fcntl.fcntl(speech, fcntl.F_SETPIPE_SZ, 4096)
    os.set_blocking(speech, False)
    os.set_blocking(mic, False)

    poll = select.poll()
    poll.register(proxy, select.POLLIN)
    poll.register(mic, select.POLLIN)
    # nothing to write here, it only tells when pacat is gone
    poll.register(speech, 0)
    rest = b""
    try:
        while True:
            for fd, event in poll.poll():
                if not event & select.POLLIN:
                    sys.exit("the sound of the call stopped")
                if fd == proxy:
                    data = os.read(proxy, CHUNK)
                    try:
                        os.write(speech, data)
                    except BlockingIOError:
                        pass    # late speech is no use
                else:
                    rest += os.read(mic, 16 * CHUNK)
                    while len(rest) >= CHUNK:
                        os.write(proxy, rest[:CHUNK])
                        rest = rest[CHUNK:]
    finally:
        for p in (play, record):
            p.terminate()


if __name__ == "__main__":
    # terminate() of the caller has to reach pacat and parec
    import signal
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    main()
