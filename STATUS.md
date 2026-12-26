# Status

What works on the Xiaomi POCO F4 / Redmi K40S (`munch`).
Last updated: 2026-12-24.

| | Meaning |
|---|---|
| ✅ Works | tested on the phone |
| 🟡 Partial | usable, with the limits in the notes |
| ❌ Broken | doesn't work, or not started yet |
| ❔ Untested | set up in the port, but nobody has tried it |

Technical details and history: [docs/MILESTONES.md](docs/MILESTONES.md).

### General

| Feature | Status | Notes |
|---|---|---|
| Flashing | 🟡 Partial | Root filesystem flashed to its own partition, kernel started with `fastboot boot`. A permanent install is untested |
| Internal storage | ✅ Works | |
| Screen | ✅ Works | 120 Hz |
| 60 Hz mode | ❌ Broken | The panel flickers while something moves. Phosh ignores the setting anyway (fix ready in `device/phoc`, not in the images) |
| Touchscreen | ✅ Works | |
| Buttons | ✅ Works | |

### Power

| Feature | Status | Notes |
|---|---|---|
| Battery level | ✅ Works | |
| Charging | 🟡 Partial | Slow, about 0.7 A into the battery |
| 67 W fast charging | ❌ Broken | The charge pumps have no driver yet |
| Suspend | 🟡 Partial | Sleeps and wakes, but the chip never reaches its deepest sleep: about 185 mA |
| Waking up for calls and SMS | ✅ Works | Rings almost at once. The modem also wakes the phone now and then to save its settings. Mobile data doesn't wake it |

### Multimedia

| Feature | Status | Notes |
|---|---|---|
| 3D acceleration | ✅ Works | |
| Video decoding (hardware) | ⛔ Off | Plays H.264 and HEVC, but skipping can freeze the whole phone, so it is off by default. Videos play on the CPU. Cause unknown, see [milestones](docs/MILESTONES.md) |
| Speakers | ✅ Works | Stereo. Crackle at 90-100% volume, no speaker protection |
| Earpiece | ✅ Works | |
| Microphones | ✅ Works | Main, top, or both as a stereo microphone. Calls use one |
| USB-C headphones (analog) | ❔ Untested | |
| Main camera | ✅ Works | 16 MP mode, 30 fps, photos and videos. Autofocus works most of the time but is slow, no tap to focus. Only tested with the OV64B40 module |
| Ultra-wide camera | ✅ Works | 30 fps. Noisy, colours not calibrated |
| Macro camera | ✅ Works | Only digital gain, colours not calibrated |
| Front camera | ✅ Works | 5 MP mode, colours not calibrated |
| Camera flash | ✅ Works | Flashlight, with brightness slider |
| IR blaster | ✅ Works | The LED sends, not tried on a real device yet. Needs root for now |

### Connectivity

| Feature | Status | Notes |
|---|---|---|
| Wi-Fi | ✅ Works | |
| Bluetooth | ✅ Works | |
| Bluetooth audio | 🟡 Partial | Media works, and the output can be switched. No call audio, and the output doesn't go back to the headphones after a call |
| NFC | ✅ Works | Reading tags, with the GNFC app: text, links, contacts. NFC is only on while the app is open. No writing, no payments |
| GPS | ✅ Works | Also behind a window. The first position takes 24 to 78 s, no assistance data is used |
| USB networking | ✅ Works | |
| USB OTG | ✅ Works | |

### Modem

| Feature | Status | Notes |
|---|---|---|
| Calls | 🟡 Partial | Sound works both ways, on earpiece and speaker, not over Bluetooth. Was silent once after several sleeps, until a reboot |
| VoLTE | ❌ Broken | Calls drop to 2G |
| SMS | ✅ Works | |
| Mobile data | ✅ Works | 4G and 5G |
| Dual SIM | 🟡 Partial | One SIM is used at a time, switching takes about 3 s |
| Inserting a SIM while running | ✅ Works | |
| Modem after suspend | ✅ Works | Since kernel r28, in short sleeps. No long test yet |

### Sensors

| Feature | Status | Notes |
|---|---|---|
| Accelerometer | ✅ Works | Auto-rotate |
| Gyroscope | ✅ Works | Live values with `munch-sensors`, apps can't use it yet |
| Magnetometer | ✅ Works | Compass |
| Ambient light | ✅ Works | |
| Proximity | ❌ Broken | No real sensor: Android measures with ultrasound through the earpiece, not ported yet. The screen stays on in calls |
| Haptics | ✅ Works | |
| Fingerprint | ✅ Works | Goodix sensor only: enrolling in Settings, unlocking the lock screen while the screen is on. After a boot and after 5 wrong fingers the PIN is needed. Not for the login screen or sudo. Phones with the FPC sensor: not supported |

### Miscellaneous

| Feature | Status | Notes |
|---|---|---|
| Full disk encryption | ❔ Untested | |
| Local builds | ✅ Works | See [docs/BUILDING.md](docs/BUILDING.md) |
| GitHub Actions builds | ❔ Untested | Planned for when the port is finished |
