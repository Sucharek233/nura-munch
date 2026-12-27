# Milestones

Technical details and history behind [STATUS.md](../STATUS.md).

✅ done · 🚧 in progress · ❌ not started

| | Milestone | State |
|---|---|---|
| M0 | Repo, packages, CI | 🚧 CI run pending |
| M1 | Boot with a munch device tree | ✅ |
| M2 | Display and touch | ✅ except 60 Hz |
| M3 | Battery and charging | 🚧 |
| M4 | Audio | ✅ |
| M5 | Haptics | ✅ |
| M6 | Sensors | 🚧 proximity missing |
| M7 | Modem, calls, GPS | 🚧 |
| M8 | Cameras | 🚧 |
| M9 | Suspend, thermal, long soak test | 🚧 |

## M0: repo, packages, CI

- Builds locally with pmbootstrap. The CI run comes at the end.

## M1: munch device tree

No alioth device tree any more. GPU, display, touch, Wi-Fi, Bluetooth, USB
gadget and USB host work. Changes from the alioth DTS it started from (see
`git log -- device/linux-postmarketos-qcom-sm8250-munch/sm8250-xiaomi-munch.dts`):

- regulators set to stock munch values (L13A, L5C, L3C, PM8008 LDOs)
- battery: 4500 mAh, charge voltage 4.45 V (stock non-FCC float)
- fuel gauge: BQ27Z561 on i2c16 instead of the unused PM8150B FG
- removed alioth cameras and CS35L41 amps (they touched munch's
  fingerprint rail and the TFA9874 reset line)
- FSA4480 moved to i2c11; AW86927 haptics added on i2c15
- munch's own firmware (zap, ADSP, SLPI); CDSP off

## M2: display and touch

- Native L11R panel driver (0004) at 120 Hz; touch on the FT3658U id (0005).
- Screen off/on works.
- 60 Hz, parked. Two problems:
  - phoc ignores every mode but the preferred one and still reports success.
    `device/phoc` fixes that. It is not part of the images, because it would
    offer a mode that flickers. Without it:
    `wlr-randr --output DSI-1 --custom-mode 1080x2400@60Hz`
  - the panel flickers at 60 Hz, only while something moves on the screen. The
    setup commands are the same as stock's. No change from stock's flat mode,
    its timing switch or its wake-up commands. With the panel at 120 Hz and the
    display controller at 60 it flickers too, with artefacts at the top.
  - ideas: keep the DSI clock of 120 Hz (ours drops by a quarter, stock uses
    1.1 GHz for all rates), measure TE and line the frames up with it, the
    stock 90 Hz mode, or 120 Hz with phosh drawing at most 60 frames

## M3: battery and charging

- BQ27Z561 fuel gauge reads.
- PD negotiates 9 V/3 A, but charging is slow (~0.7 A into the battery) even
  with the 0003 TCPM input-limit patch. Fast charge is capped at 1.5 A.
- The charge pumps (67 W) have no driver. Parked.

## M4: audio

- **Speakers:** 2x TFA9874 on TERT MI2S through mainline tfa987x and the sm8250
  sound card, left = top, right = bottom, UCM "Speaker".
- **Crackle at 90-100%:** no limiter and no speaker protection (Android runs it
  in the DSP). The amps' boost converter is off on purpose for that reason, and
  is the likely cause. Options: lower amp gain or a limiter.
- **Microphones:** WCD938x on SoundWire. Main mic (AMIC1/ADC1) is UCM "Mic", top
  mic (AMIC5/ADC4) is "Mic2", both together (stereo, top is left) are "Mic3".
  PulseAudio opens the PCM before it enables the device, and the driver takes the
  SoundWire channels and decimators at that moment: they have to stay on, or
  changing the microphone gives silence. Calls need a mono port, so
  `munch-callaudio` reduces the stereo mic to the bottom one. Confirmed on
  r39, also in a real call.
- **Earpiece:** GPIO 127 switch, UCM "Earpiece".

## M5: haptics

- AW86927 driven at 170 Hz with a feedbackd theme; taps can be felt everywhere.

## M6: sensors

- Through the SLPI with munch's sensor registry: accelerometer (auto-rotate),
  light, compass.
- Gyroscope: works, about 26 values per second. iio-sensor-proxy has no interface
  for it, nor for raw accelerometer values. `munch-sensors` shows them, also as
  CSV or JSON. Only checked lying still so far.
- Proximity: the SSC exposes no proximity sensor. Android uses ultrasound from
  Elliptic Labs instead: a tone from the earpiece, its echo through a microphone,
  evaluated on the ADSP. It only knows near (0) and far (5 cm). Not ported yet.
  - Our `adsp.mbn` has the module, and also Xiaomi's own one ("MIUS", module
    0x1000A211, answers with opcode 0x0FF10208, 0 near / 1 far). Protocol:
    `techpack/audio/dsp/{elliptic,mius}` in Xiaomi's sm8250 kernels (GPL).
  - Settings in stock (munch_global_images_OS1.0.12.0.ULMMIXM_14.0, vendor
    `etc/mixer_paths_overlay_static.xml`): microphone ADC3 through
    TX_CODEC_DMA_TX_4, mono, 96 kHz; tone on TERTIARY_MI2S_RX with the amplifiers'
    "handset" profile; mode 1095 for the earpiece, 1098 for the speaker.

## M7: modem, calls, GPS

SDX55, ported from alioth: kernel 0007, `munch-modem`, patched ModemManager.

- **Network:** LTE, 5G, mobile data and SMS; starts at boot.
- **Startup:** firmware goes out in 32 KB writes: registered 37 s after kernel
  start instead of 78 s.
- **SIMs:** works with both, or one in either slot (the both-slots-filled limit
  seen on alioth does not apply here). With two, both register but ModemManager
  uses one at a time. It can switch (0101, "SIM slot" in Settings or
  `mmcli --set-primary-sim-slot`, 3 s); the choice is saved at shutdown and
  restored at boot.
- **SIM tray:** cards put in while running are set up by `munch-sim-watch`
  (works with the real tray; keeping the selected SIM is only simulated).
- **Careful:** never ask the modem to register within ~2 s of a SIM switch. It
  got stuck searching on both SIMs until a reboot.
- **Call audio** (`munch-callaudio`, patched `callaudiod`, kernel 0009): the DSP
  and the modem exchange speech over MHI (`mhi_satellite`, `q6voice`). Both
  directions, volume (through the amplifiers' gain) and the speaker button are
  tested. The mute button isn't confirmed.
- **Bluetooth in calls:** works with a WH-CH720N, both directions. Android links
  the DSP and the Bluetooth chip over SLIMbus, which mainline lacks for this
  chip. Here the DSP's proxy ports (0x2000, 0x2001) hand the sound to the
  processor (`q6afe-proxy`, kernel 0023), and `callaudio-headset` carries it to
  PulseAudio's headset profile. That profile needs RFCOMM in the kernel. The
  speaker button moves a call to the phone and back in about a second. Not
  tested: mute with a headset, a headset that is turned off during a call.
- **PulseAudio crash:** it aborted once when a call on the headset ended. A sound
  that a notification had turned down moved to another output, which 17.0 can't
  take. Reproduced without a call. Fixed in our `pulseaudio` package, not
  confirmed on the phone yet.
- **Mailbox:** the memory DSP and modem exchange speech in is set up as soon as
  they are linked (`auto_mailbox`). When it waited for the first call and that
  came late, the whole boot had silent calls without any error.
- **Crash in a long suspend:** the modem asks the host to store its settings and
  asserts when nobody answers. In place: WAKE# (GPIO 87) armed in the MHI driver,
  radio off before shutdown, retries when the modem starts in crash dump mode,
  and `munch-modem-recover` for a crashed modem. A 15 min suspend survived.
- **GPS** is in the modem, through ModemManager (QMI LOC). When ModemManager sets
  the modem up, it blocks position requests from the network (engine lock "MT").
  The SDX55 then refuses the phone's own requests too: `Couldn't start GPS
  engine: ... 'GeneralError'`. Patch 0102 takes the lock off while GPS runs.
  Unlocking it once from `munch-modem` did not help, ModemManager starts later.
  Behind a window: position after 24 to 78 s, 9 to 10 satellites, HDOP 0.5. No
  assistance data is used (0101 skips asking for it, the modem never answers).
- Not started: VoLTE.

### Waking up on calls and SMS

Works since kernel r28. What it took:

- **The modem stays active in suspend** (kernel 0011), like stock's
  `qcom,drv-supported`. In MHI M3 it holds its messages back without any signal
  (no WAKE#, no PME), and with the link off (r18, r19) it doesn't come back.
- **Its interrupts go to the GIC** (`mbi-ranges` and `msi-map` in the device
  tree), the same doorbell and lines as `qcom,pcie2_msi` in stock. The MSI
  receiver of the PCIe controller only got the interrupts of the data rings. All
  other messages were polled every 2 ms, and polling stops in suspend. The modem
  crashed when nobody answered its request to save its settings (EFS). That
  crash is what woke the phone for calls on r22 and r23.
- **Its messages are hard wakeup events** (kernel 0011). Suspend-to-idle ignores
  soft ones.
- With real interrupts the modem starts to talk at once, which broke its start:
  - its HELLO came before ours, so our services (tqftpserv) were never announced:
    kernel 0013 retries
  - the M3 cycle after the start hit the file loading: it now runs before the
    channels open, like in stock
- **Votes for CX and memory bandwidth** (kernel 0012) follow stock. They did not
  fix the crash by themselves.

Tested on r28, unplugged: three calls and SMS woke the phone almost at once, and
ringing stopped when the caller hung up. Open:

- a long sleep (over 5 minutes) and standby drain
- **call audio was silent for one whole boot**, a reboot fixed it. Very likely
  solved: seen again on 2026-12-27, first call 13 minutes after the start and no
  sleep before it. The mailbox was only set up at that call. Since it is set up
  at the start, a first call after 28 minutes had sound. Calls after a long
  sleep haven't been tested with it
- the phone stays awake for a while after a settings save
- the 2 ms polling still runs while the phone is awake and may not be needed now
- mobile data doesn't wake the phone: ModemManager and NetworkManager disconnect
  it before sleep

## Small things: infrared, video, NFC

- **Infrared** (kernel r29): `ir-spi`, `/dev/lirc0`. The device tree had
  `led-active-low` from an alioth reference; stock munch doesn't, and it would
  light the LED in the gaps.
- **Video decoding** (kernel r29): the `iris` driver instead of `venus`, with
  munch's signed `venus` firmware from the stock ROM
  `munch_global_images_OS1.0.12.0.ULMMIXM_14.0`. H.264, HEVC and VP9 give exactly
  the same pictures as software decoding. 150 frames of 1080p H.264 to the GPU:
  0.4 to 0.5 s of CPU time, 2.6 s in software. Reading the pictures with the CPU
  is slow (uncached memory), so players have to pass them on to the GPU.
- **NFC**: the kernel driver finds tags, `neard` makes them available to apps.
  App: [GNFC](https://salsa.debian.org/manut/gnfc), found through the
  [postmarketOS wiki](https://wiki.postmarketos.org/wiki/NFC), with changes for
  phones (`device/gnfc`). NFC is only on while the app is open.

### Parked: hardware video decoding freezes the phone

Off by default since device package r16 (`munch-no-iris.conf`). Playing works,
skipping quickly through a video hangs the phone sooner or later.

What is known:

- One CPU core hangs for good and doesn't react to anything. The rest starves.
- In the recorded freeze (kernel r30, HEVC) that core was not running the video
  driver. Its last traced step was a CPU clock change. That is only the last
  *traced* step, not necessarily the place where it hung.
- The driver saw `sys error ... data1:11` from the video firmware 5 to 6 ms
  *after* that core's last step. So the recovery from that error is not the
  cause. Both may come from the same problem, for example on the bus or in
  memory. What code 0x11 means is not confirmed.
- One earlier freeze (r29 with the r30 driver) showed no firmware error in the
  trace that reached the PC.
- VP9 also fails on a single skip: the firmware returns old, empty buffers.
  Patch 0014 is meant to fix that, not verified. Patch 0015 closes holes in the
  recovery from a firmware crash, found by reading the code. It did not stop
  the freeze.
- VLC never uses this decoder, it only knows VA-API and VDPAU.

To resume: the kernel keeps its log over a forced reboot (`ramoops`, collected
in `/var/lib/systemd/pstore`) and has lockup detectors. Set
`kernel.hardlockup_panic=1`, `kernel.panic=0` and
`kernel.ftrace_dump_on_oops=1`, trace the functions of interest, load
`qcom_iris` and skip through a video. Boot this kernel again right after the
forced reboot, Android might overwrite the log. Not tried yet: fixed high clock
and bandwidth votes for the video chip, and CPU frequency scaling switched off.

## M8: cameras

- **Ultra-wide (OV8856):** upstream driver. Its BGGR modes reset the sensor
  after the clock setup, so it ran at 24 fps instead of 30 (patch 0016, which
  also adds the crop rectangles libcamera asks for). `ov8856.yaml` has the black
  level and borrowed colour matrices.
- **Front (IMX596), macro (GC02M1), main (OV64B40 or IMX582):** no drivers in
  Linux. `munch-camera` (patch 0017) covers them all and loads their register
  tables from the firmware package. It tells the two main sensors apart by their
  chip ID. Tables and wiring were proven by the hakios port.
- **Main camera link:** the OV64B40 uses C-PHY, which camss didn't support
  (patch 0018, register values from the Android kernel). camss also never set the
  clock of the path to the memory: at 19.2 MHz the writer gave up after the first
  frame (patch 0019).
- The camera names come from `50-munch-cameras.conf` (WirePlumber).
- A regulator voltage between two steps makes the driver refuse the whole PMIC.
  L3C at 1.21 V meant no storage and no display, so no boot.
  `scripts/check-regulators.py` runs before every build and catches that.
- All connected sensors must probe, or no camera shows up at all: camss waits
  for every one of them.

Fine tuning, for later:

- Noise: in dim rooms exposure (33 ms) and gain (16x) are both at their limits,
  more light needs fewer frames per second. The ultra-wide's 1632x1224 mode had
  the wrong link frequency and only half the exposure time, fixed in patch 0016.
  That made no visible difference to the noise in the camera app.
- Colours and black level per sensor (tuning files).
- Bitrate of recorded videos.
- Analogue gain of the macro camera, its steps aren't documented.
- Autofocus: done in our `libcamera` package (patch 0003): it measures the
  sharpness, scans the lens (`focus_absolute`, DW9800V) and scans again when the
  scene changes. It works most of the time but is slow: one measurement every 4
  frames, up to 18 per scan. Missing: tap to focus, manual focus.
- The ultra-wide failed to start once in about 25 tries (I2C timeout on the first
  register write).
- After using `cam` or `media-ctl` directly, run `media-ctl -d /dev/media0 -r` and
  restart WirePlumber. It doesn't notice changed links, and the camera app then
  says "Could not play camera stream".
- Slow dark start: libcamera didn't know the sensors and used a slow fallback
  for the exposure. Patch 0004 adds them.
- Phones with the Ofilm module (IMX582, D-PHY) need another link in the dts.

## M9: suspend, thermal, soak test

- **s2idle** suspend and resume work.
- **Screen:** it stayed on into suspend, so the first power press after waking
  turned it off. `munch-blank-before-sleep` now turns it off before sleep.
- **SoC low-power states are never reached** (`qcom_stats` aosd/cxsd/ddr counts
  stay 0). Measured about 185 mA asleep (59 mAh in 17 min, including ~2 min
  awake), before the PCIe change below. The CPU cluster powers down and the audio
  blocks suspend, but the ADSP never sleeps and USB, UFS and PCIe stayed powered.
- Causes fixed so far:
  - interconnect sync_state waited for a missing crypto driver and kept maximum
    bandwidth votes: `fw_devlink.sync_state=timeout`
  - the main mic stayed powered, codec outputs weren't routed in the DTS
  - the Wi-Fi PCIe link stayed up in sleep: kernel 0010
- **SLPI crash on every suspend:** the freezer made fastrpc repeat a pending call
  (reproduced with SIGSTOP/SIGCONT on hexagonrpcd). Fixed by kernel 0008.
- The phosh suspend button is enabled with `enable-suspend`.
- Thermal and the long soak test: not started.
