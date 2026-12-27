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
- **Calls work**, on the earpiece, the loudspeaker and Bluetooth headsets. They
  drop to 2G, there is no VoLTE yet. The loudspeaker is kept 5 dB quieter in
  calls than in media.
- **Calls and SMS wake a sleeping phone.**

## Credits

**Fingerprint sensor.** This is mostly the work of Dawid Wrobel (wrobelda), who
got the same kind of sensor going on the Xiaomi Pad 5 Pro 5G. We adapted it to
the F4's sensor application, which lays out its messages differently.

- [goodix-fp-spi-linux](https://github.com/wrobelda/goodix-fp-spi-linux):
  overview, documentation and the udev rule
- [linux](https://github.com/wrobelda/linux), branches `goodix-fp-spi` and
  `qcom-qseecom-tee`: the two kernel drivers (patches 0021 and 0022)
- [qsee-supplicant](https://github.com/wrobelda/qsee-supplicant): the service
  that stores files for the secure world
- the `goodixqsee` driver for [libfprint](https://gitlab.freedesktop.org/libfprint/libfprint)
- [beryllium_fpc](https://github.com/yarons/beryllium_fpc): the warning not to
  touch the sensor's SPI controller from Linux
- Alpine Linux: the libfprint package ours is based on
- GNOME [GDM](https://gitlab.gnome.org/GNOME/gdm): the settings schema that
  makes GNOME Settings show its fingerprint page
- Xiaomi's stock ROM `munch_global_images_OS1.0.12.0.ULMMIXM_14.0`: the sensor
  application `gfmun`, and its message layout, worked out from `libgf_hal.so`

**NFC app.** [GNFC](https://salsa.debian.org/manut/gnfc) (GPL-3.0-or-later),
packaged for Debian by Manuel Traut, with a few changes of ours, and
[neard](https://github.com/linux-nfc/neard). Found through the
[postmarketOS wiki](https://wiki.postmarketos.org/wiki/NFC).

**Calls on Bluetooth headsets.**

- Qualcomm's msm-4.19 audio drivers, as published in
  [LineageOS' kernel for Xiaomi SM8250](https://github.com/LineageOS/android_kernel_xiaomi_sm8250/tree/lineage-20/techpack/audio):
  the messages for the DSP's proxy ports (patch 0023)
- hakios-alioth: the hint that calls stay silent unless the voice mailbox is set
  up before the first one (`voice_mailbox_early`)
- Dylan Van Assche's [draft for sdm845](https://gitlab.com/sdm845-mainline/linux/-/merge_requests/99):
  how the SLIMbus way would look. Not used

Sources for the other hardware are listed in [docs/HARDWARE.md](docs/HARDWARE.md)
and in the headers of the patches.

## Building

See [docs/BUILDING.md](docs/BUILDING.md).
