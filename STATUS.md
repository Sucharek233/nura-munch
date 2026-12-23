# Status

Legend: ✅ works on device · 🧪 built, untested · 🚧 in progress · ❌ not started

| Milestone | Area | State |
|---|---|---|
| M0 | Repo scaffold, packages, CI | ✅ builds locally; CI run pending |
| M1 | Boot with a munch-native DTS (no alioth DTS) | ✅ boots; GPU, display, touch, Wi-Fi, BT, USB gadget + host |
| M2 | Display (L11R panel driver) + touch | ✅ native L11R panel driver (0004) at 120 Hz; touch on FT3658U id (0005); screen off/on OK. 🚧 60 Hz: phosh reverts to 120 Hz on apply |
| M3 | Battery: BQ27Z561 fuel gauge, munch charge limits | 🚧 fuel gauge reads; PD negotiates 9 V/3 A but charging is still slow (~0.7 A into the battery) even with the 0003 TCPM input-limit patch; fast charge capped at 1.5 A; no charge pumps (67 W) |
| M4 | Speakers: 2× TFA9874 on TERT MI2S, UCM | ✅ both amps play (left=top, right=bottom) via mainline tfa987x + sm8250 sndcard; UCM "Speaker" sink in PulseAudio; sound good in phosh; crackle only at 90-100% (no limiter: consider lower amp gain or a limiter). No speaker protection (Android runs it in the DSP); mics: WCD938x on SoundWire, main mic (AMIC1/ADC1) as UCM "Mic" source, top mic (AMIC5/ADC4) as "Mic2", one at a time; earpiece via GPIO 127 switch as UCM "Earpiece" works. Amp boost converter is off on purpose (no speaker protection), likely cause of the crackle |
| M5 | Haptics: AW86927 | ✅ 170 Hz drive + feedbackd theme, taps felt everywhere |
| M6 | Sensors via SLPI (munch sensor registry) | ✅ accel (auto-rotate), light, compass; 🚧 proximity: SSC exposes no proximity sensor (TCS3701 prox not coming up) |
| M7 | Modem (SDX55) data/voice, GPS | 🚧 ported from alioth (kernel 0007, `munch-modem`, patched ModemManager). ✅ LTE, 5G, mobile data and SMS; starts at boot; works with both SIMs, or one SIM in either slot (the both-slots-filled limit seen on alioth does not apply here). With two SIMs both register, but ModemManager uses one at a time; it can switch (0101, "SIM slot" in Settings or `mmcli --set-primary-sim-slot`, 3 s) and the choice is saved at shutdown and restored at boot. Firmware goes out in 32 KB writes: registered 37 s after kernel start instead of 78 s. SIM cards put in while running are set up by `munch-sim-watch` (works with the real tray; keeping the selected SIM only simulated). Never ask the modem to register within ~2 s of a SIM switch: it got stuck searching on both SIMs until a reboot. ❌ call audio (calls connect, silent), GPS not started. A long suspend (~5 min) crashed the modem: it asks the host to store its settings and asserts when nobody answers. Now: WAKE# (GPIO 87) armed in the MHI driver, radio off before shutdown (clean reboot verified), retries when the modem starts in crash dump mode, `munch-modem-recover` restarts a crashed modem. A 15 min suspend survived, but WAKE# has not fired yet, so waking for settings, SMS or calls is unproven ✅ **Call audio** (kernel r17, `munch-callaudio`, patched `callaudiod`): the DSP and the modem exchange speech over MHI (`mhi_satellite`, `q6voice`); both directions tested, volume through the amplifiers' gain, speaker button. Not confirmed: mute button. |
| M8 | Cameras (wide + front first) | ❌ |
| M9 | Suspend, thermal, long soak test | 🚧 s2idle suspend/resume works, but the SoC never reaches its low-power states (qcom_stats aosd/cxsd/ddr counts stay 0), so standby drain is probably high. One cause found: interconnect sync_state waited for a missing crypto driver and kept maximum bandwidth votes; released with `fw_devlink.sync_state=timeout` (not enough alone, counts still 0). Second one, fixed: the main mic stayed powered because the codec outputs were not routed in the DTS. The CPU cluster does power down in s2idle, and the audio blocks suspend, but the ADSP still never sleeps and both PCIe links, USB and UFS stay powered. Measured about 185 mA asleep (59 mAh in 17 min, including ~2 min awake). The SLPI crashed on every suspend because the freezer made fastrpc repeat a pending call (reproduced with SIGSTOP/SIGCONT on hexagonrpcd); fixed by kernel 0008, sensors and auto-rotate survive suspend. Phosh suspend button enabled with `enable-suspend` |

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
