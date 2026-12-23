# Status

Legend: ✅ works on device · 🧪 built, untested · 🚧 in progress · ❌ not started

| Milestone | Area | State |
|---|---|---|
| M0 | Repo scaffold, packages, CI | ✅ builds locally; CI run pending |
| M1 | Boot with a munch-native DTS (no alioth DTS) | ✅ boots; GPU, display, touch, Wi-Fi, BT, USB gadget + host |
| M2 | Display (L11R panel driver) + touch | ✅ native L11R panel driver (0004) at 120 Hz; touch on FT3658U id (0005); screen off/on OK. 🚧 60 Hz: phosh reverts to 120 Hz on apply |
| M3 | Battery: BQ27Z561 fuel gauge, munch charge limits | 🚧 fuel gauge reads; PD negotiates 9 V/3 A but charging is still slow (~0.7 A into the battery) even with the 0003 TCPM input-limit patch; fast charge capped at 1.5 A; no charge pumps (67 W) |
| M4 | Speakers: 2× TFA9874 on TERT MI2S, UCM | ✅ both amps play (left=top, right=bottom) via mainline tfa987x + sm8250 sndcard; UCM "Speaker" sink in PulseAudio; sound good in phosh; crackle only at 90-100% (no limiter: consider lower amp gain or a limiter). No speaker protection (Android runs it in the DSP); mics: WCD938x on SoundWire, main mic (AMIC1/ADC1) as UCM "Mic" source, top mic (AMIC5/ADC4) works, not exposed yet; earpiece via GPIO 127 switch as UCM "Earpiece" works. Amp boost converter is off on purpose (no speaker protection), likely cause of the crackle |
| M5 | Haptics: AW86927 | ✅ 170 Hz drive + feedbackd theme, taps felt everywhere |
| M6 | Sensors via SLPI (munch sensor registry) | ✅ accel (auto-rotate), light, compass; 🚧 proximity: SSC exposes no proximity sensor (TCS3701 prox not coming up) |
| M7 | Modem (SDX55) data/voice, GPS | 🚧 ported from alioth (kernel 0007, `munch-modem`, patched ModemManager). ✅ LTE, 5G, mobile data and SMS; starts at boot; works with both SIMs, or one SIM in either slot (the both-slots-filled limit seen on alioth does not apply here). With two SIMs, slot 1 is always used. ❌ call audio (calls connect, silent), GPS not started. A long suspend (~5 min) crashed the modem: it asks the host to store its settings and asserts when nobody answers. A 12 min suspend survived, but WAKE# (GPIO 87) was not active yet, so probably by luck. Built, not tested yet: WAKE# set up in the MHI driver, retries when the modem starts in crash dump mode after a warm reboot, radio off before shutdown, `munch-modem-recover` restarts a crashed modem |
| M8 | Cameras (wide + front first) | ❌ |
| M9 | Suspend, thermal, long soak test | 🚧 s2idle suspend/resume works, but the SoC never reaches its low-power states (qcom_stats aosd/cxsd/ddr counts stay 0), so standby drain is probably high. One cause found: interconnect sync_state waited for a missing crypto driver and kept maximum bandwidth votes; released with `fw_devlink.sync_state=timeout` (not enough alone, counts still 0). Second one: the main mic stayed powered because the codec outputs were not routed in the DTS, so the ADSP never slept; fix untested. The SLPI crashed on every suspend because the freezer made fastrpc repeat a pending call (reproduced with SIGSTOP/SIGCONT on hexagonrpcd); kernel 0008, untested. Until then phosh loses auto-rotate until the next login, although iio-sensor-proxy is restarted. Phosh suspend button enabled with `enable-suspend` |

## M1 notes: munch DTS vs the alioth DTS it started from

Done (see `git log -- device/linux-postmarketos-qcom-sm8250-munch/sm8250-xiaomi-munch.dts`):

- regulators set to stock munch values (L13A, L5C, L3C, PM8008 LDOs)
- battery: 4500 mAh, charge voltage 4.45 V (stock non-FCC float)
- fuel gauge: BQ27Z561 on i2c16 instead of the unused PM8150B FG
- removed alioth cameras and CS35L41 amps (they touched munch's
  fingerprint rail and the TFA9874 reset line)
- FSA4480 moved to i2c11; AW86927 haptics added on i2c15
- munch's own firmware (zap, ADSP, SLPI); CDSP/Venus off (no firmware yet)

Still interim (from alioth, proven on munch): AMS667 panel driver, FT8756
touch driver. Replaced at M2 by the L11R panel / FT3658U drivers.

What to check on first boot: `dmesg` for the bq27z561 (`upower -d` battery
% vs Android), aw86927 chip-id probe, remoteproc adsp/slpi start.
