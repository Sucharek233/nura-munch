# nura-munch

A postmarketOS (Nura) port for the **Xiaomi POCO F4 / Redmi K40S** (`munch`,
Snapdragon 870 / SM8250-AC), built on the postmarketOS mainline SM8250 kernel
fork.

This is a *munch* port, not an alioth port running on munch: every hardware
description here (device tree, firmware, charge limits, panel, audio) comes
from munch's own stock device tree and firmware.

## Layout

| Path | What |
|---|---|
| `device/device-xiaomi-munch/` | device package: deviceinfo, UCM, services |
| `device/linux-postmarketos-qcom-sm8250-munch/` | kernel package: config, `sm8250-xiaomi-munch.dts`, driver patches |
| `device/firmware-xiaomi-munch/` | firmware package |
| `config/` | pmbootstrap configuration used locally and in CI |
| `scripts/` | build helpers (WSL / Linux) |
| `docs/` | hardware map, sources, bring-up notes |
| `.github/workflows/` | CI image builds |

## Status

What works and what doesn't: [STATUS.md](STATUS.md). Technical details and
history: [docs/MILESTONES.md](docs/MILESTONES.md). Hardware facts and where each
one comes from: [docs/HARDWARE.md](docs/HARDWARE.md).

## Known behaviour

- **Phosh sits on the loading screen for up to ~30 s right after boot.**
  The sensors run on the SLPI DSP, which only comes up about 35 s after
  boot. Phosh checks for an accelerometer just once, when it starts, so a
  login before that would leave you without auto-rotate until the next
  login. The device package therefore makes phosh wait (at most 30 s) for
  iio-sensor-proxy to report the accelerometer
  (`/usr/lib/systemd/user/mobi.phosh.Shell.service.d/50-munch-wait-accel.conf`).
  A later login is not delayed.
- **Mobile network shows up about a minute after boot.** The SDX55 modem has
  no storage of its own: on every boot the phone copies its firmware from the
  modem partition and feeds it over PCIe. The partitions with the IMEI and
  calibration are only read, never written.
- **With two SIMs, one is used at a time.** Switch with `mmcli -m any --set-primary-sim-slot=2` (about 3 s).
  One SIM works in either slot.
- **Calls work**, on the earpiece and the loudspeaker. They drop to 2G, there is
  no VoLTE yet. The loudspeaker is kept 5 dB quieter in calls than in media.
- **An incoming call doesn't wake a sleeping phone yet.**

## Building

See [docs/BUILDING.md](docs/BUILDING.md).
