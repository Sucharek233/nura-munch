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

See [STATUS.md](STATUS.md). Hardware facts and where each one comes from:
[docs/HARDWARE.md](docs/HARDWARE.md).

## Building

See [docs/BUILDING.md](docs/BUILDING.md).
