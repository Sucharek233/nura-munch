# POCO F4 (munch, SM8250-AC) hardware map for a mainline device tree

Sources, and the short names used in the SOURCE columns:

| Tag | File |
|---|---|
| `DTS:N` | `munch-firmware/dts/munch.dts`, line N. This is the decompiled stock DTB **with the DTBO already merged** (it holds the munch-only nodes: `focaltech@0`, `tfa98xx@34`, `qcom,mdss_dsi_l11r_*`, ...), so phandles resolve inside it. Model `"Qualcomm Technologies, Inc. xiaomi munch"`, `qcom,msm-id = <0x164 0x20001>` (356, SM8250 v2.1), `qcom,board-id = <0x32 0>` (DTS:3-10) |
| `DTBO` | `munch-firmware/dtbo.img`, one entry, decoded with a small FDT parser. It differs from DTS in places (see the Conflicts section) |
| `HAK` | `munch-ref/hakios-xiaomi-munch/devices/munch/` (README.md is dated 30 Nov 2026; device.conf is older, 19 Nov) |
| `WoA` | `munch-ref/WoA-xiaomi-munch/ref/linux/` |
| `BD` / `PMOS` | `munch-ref/BareDroid/dts/sm8250-xiaomi-munch.dts` / `munch-ref/pmos-munch/dts/sm8250-xiaomi-munch-headless.dts` |
| `ALOG` | `alioth-ref/logs/dmesg.txt` (alioth kernel booted on munch; cmdline `msm_drm.dsi_display0=qcom,mdss_dsi_l11r_38_08_0a_dsc_cmd:`, `androidboot.product.hardware.sku=munchg`, `hwc=GLOBAL`, `hwversion=F.19.0`) |

How to read the tables:

- GPIO numbers are TLMM pins unless they say `PM8150 GPIOn`. Interrupt flags are written as in the stock DT: `0x2008` = level-low and `0x2002` = falling edge (the 0x2000 bit is a downstream wake/oneshot flag), `0x2001` = rising edge.
- QUP numbering: stock `qupv3_seN` uses the same N as mainline `i2cN`/`spiN`/`uartN`:
  - QUP0: SE0-7 at 0x980000-0x99c000
  - QUP1: SE8-13 at 0xa80000-0xa94000
  - QUP2: SE14-19 at 0x880000-0x894000
- PMIC naming: the stock "pm8150a_*" (RPMh `smpc`/`ldoc`/`bobc`) is **PM8150L** = mainline `pmic-id = "c"` (`vreg_l1c`, ...). PM8150 is "a".
- SPMI PMICs in the stock tree:
  - PM8150: SID 0/1
  - PM8150B: SID 2/3
  - PM8150L: SID 4/5
  - PM8009: SID 0xa/0xb (no consumer, see below)
  - PMX55 (SDX55's PMIC): SID 8/9
  - Sources: DTS:4175, 4491, 4988, 5105, 5280, 5617, 5650

---

## 1. RPMh regulators (stock ranges). Safety-critical

All are under `rsc@18200000` (DTS:5979-6890). Voltages are in µV. "init" is the stock `qcom,init-voltage`. "proxy" means `qcom,proxy-consumer-enable`: the bootloader leaves the rail on and Android holds it until a client probes, so mainline should use `regulator-boot-on` or keep a consumer on it. Mis-decoded byte strings are decoded here: `"\0\f5"` = 0x000C3500 = 800000, and `"\0/]"` = 0x002F5D00 = 3104000.

### PM8150 (pmic-id "a")

| Mainline | Stock name | min | max | init | mode | Stock consumers | DTS |
|---|---|---|---|---|---|---|---|
| s4a | pm8150_s4 | 1800000 | 1920000 | 1800000 | – | UFS vccq2; QCA6390 vdd-io (1.8 V); WCD938x rxtx/io/buck (1.8 V); VA macro micb; rtc6226 vio (disabled) | 6055 |
| s5a | pm8150_s5 | 1824000 | 2040000 | 1824000 | – | QCA6390 rfa1 (1.9 V); BT rfa1; vin of the wide-camera VANA1 GPIO LDO | 6069 |
| s6a | pm8150_s6 | 600000 | 1128000 | 600000 | – | QCA6390 aon and dig (0.95 V); BT aon and dig | 6083 |
| l2a | pm8150_l2 | 3072000 | 3072000 | 3072000 | 2 | USB HS PHY vdda33; PM8150B PD PHY | 6100 |
| l3a | pm8150_l3 | 928000 | 932000 | 928000 | 2 | (none in DT) | 6118 |
| l5a | pm8150_l5 (+_ao, _so) | 880000 | 880000 | 880000 | 4 (HPM) | **proxy**. UFS PHY, PCIe0/1/2 0.9 V, USB HS PHY vdd, DSI PHY0/1 vdda-0p9; _ao: limits isens | 6151 |
| l6a | pm8150_l6 | 1200000 | 1200000 | 1200000 | 2 | UFS vccq, ref-clk | 6191 |
| l7a | pm8150_l7 | 1800000 | 1800000 | **1704000** | 2 | macro camera (GC02M1) VIO | 6209 |
| l9a | pm8150_l9 | 1200000 | 1200000 | 1200000 | 4 | **proxy**. UFS PLL, PCIe "1p8" (really 1.2 V), SS PHY core, DSI ctrl vdda-1p2, CSIPHYs | 6229 |
| l10a | pm8150_l10 | 1800000 | 2960000 | 1800000 | 2 | (none) | 6249 |
| l12a | pm8150_l12 (+_ao, _so) | 1800000 | 1800000 | 1800000 | 2 | USB HS PHY vdda18; _ao: limits isens | 6281 |
| l13a | pm8150_l13 | **3000000** | **3000000** | 3000000 | 2 | Goodix fingerprint vdd | 6319 |
| l14a | pm8150_l14 | 1800000 | 1880000 | 1800000 | 2 | **proxy**. Panel VDDIO (panel asks 1.88 V) | 6338 |
| l15a | pm8150_l15 | 1800000 | 1800000 | 1800000 | 2 | wil6210 only (PCIe1 is disabled, so nothing populated) | 6358 |
| l16a | pm8150_l16 | 3024000 | 3304000 | 3024000 | 2 | QCA6390 BT vdd-asd (3.0-3.3 V) | 6376 |
| l17a | pm8150_l17 | 2496000 | 3008000 | 2496000 | 2 | UFS VCC | 6394 |
| l18a | pm8150_l18 | 800000 | 920000 | 800000 | 2 | SS PHY / DP 0.9 V (all disabled) | 6412 |

### PM8150L (pmic-id "c"; stock "pm8150a")

| Mainline | Stock name | min | max | init | mode | Stock consumers | DTS |
|---|---|---|---|---|---|---|---|
| s7c | pm8150a_s7 | 348000 | 1000000 | 348000 | – | (none) | 6493 |
| s8c | pm8150a_s8 | 1200000 | 1400000 | 1200000 | 1 | UFS vccq parent; QCA6390 rfa2 (1.35 V); BT rfa2; PM8008 VDD_L1_L2 input | 6510 |
| l1c | pm8150a_l1 | 1800000 | 1800000 | 1800000 | – | touch vcc_i2c (VIO) | 6526 |
| l2c | pm8150a_l2 | 1200000 | 1304000 | 1200000 | 2 | (none) | 6543 |
| l3c | pm8150a_l3 | 800000 | **1210000** | 800000 | 2 | ultra-wide camera (OV8856) VDIG 1.21 V | 6561 |
| l4c | pm8150a_l4 | 1800000 | 2800000 | 1800000 | 2 | (none) | 6579 |
| l5c | pm8150a_l5 | **1800000** | **1800000** | 1800000 | 2 | FPC fingerprint vdd | 6597 |
| l6c | pm8150a_l6 | 1800000 | 2960000 | 1800000 | 2 | SDHC2 vdd-io (SDHC disabled) | 6615 |
| l7c | pm8150a_l7 | 2856000 | 3104000 | 2856000 | 2 | (none) | 6633 |
| l8c | pm8150a_l8 | 1800000 | 1800000 | 1800000 | – | (none) | 6649 |
| l9c | pm8150a_l9 | 2704000 | 2960000 | 2704000 | 4 | SDHC2 vdd (disabled) | 6666 |
| l10c | pm8150a_l10 | 3000000 | 3312000 | 3000000 | 2 | touch VDD. The Xiaomi driver sets 3.2 V (HAK, WoA) | 6684 |
| l11c | pm8150a_l11 | 3000000 | 3000000 | 3000000 | 2 | **proxy**. Panel VCI 3.0 V | 6703 |
| bob | pm8150a_bob (+_ao) | 3008000 | 3960000 | **3312000** (ao 3008000) | 0 (ao 3) | PM8008 VDD_L3_L4 input; WCD938x micbias (3.296 V); wide-cam VANA GPIO LDO vin; OLED DVDD GPIO LDO vin; rtc6226 | 6724 |

### PM8009 ("f")

| Mainline | Stock name | min | max | init | mode | Stock consumers | DTS |
|---|---|---|---|---|---|---|---|
| s1f | pm8009_s1 | 1200000 | 1300000 | 1300000 | – | **none** | 6749 |
| s2f | pm8009_s2 | 512000 | 1100000 | 512000 | – | **none** (only `qcom,cmd_db_name = "smpf2"` in cnss, DTS:8186) | 6763 |
| l1f-l7f | pm8009_l1..l7 | 1.104 / 1.056-1.2 / 1.056-1.2 / 1.104 / 2.8-3.0 / 2.8-3.0 / 1.8 V | | | | **none** | 6780-6886 |

### Level (ARC) resources: do NOT model as voltage regulators

| Resource | Stock name | Use |
|---|---|---|
| cx.lvl | pm8150_s3_level | CX (DTS:6019) |
| mx.lvl | pm8150a_s3_level | MX (5984) |
| mmcx.lvl | pm8150a_s4_level | MMCX, **proxy** (6444) |
| gfx.lvl | pm8150a_s1_level | GFX (6427) |
| ebi.lvl | pm8150a_s6_level | EBI (6479). Mainline-style `vreg_s6c_0p88` in BD/PMOS points at this rail: leave it out |
| lcx.lvl | pm8150_l11_level | LCX (6264) |
| lmx.lvl | pm8150_l4_level | LMX (6133) |

### PM8008 camera PMIC (I2C, not RPMh)

QUP2 SE16 `i2c@888000`, GPIO 48/49. The chip is at 0x08 and its regulators at 0x09.

| Pin / input | Value |
|---|---|
| Reset | TLMM 77, active-low (`pm8008_active` drives it high; HAK: high = running) |
| IRQ | TLMM 84 (`interrupts = <0x54 1>`) |
| Enable | `pm8008-chip-en` |
| Inputs | VDD_L1_L2 = s8c; VDD_L3_L4 = bob |
| Source | DTS:33776-33918, pins DTS:18442/18457 |

| LDO | reg | Stock voltage | Consumer |
|---|---|---|---|
| L1P | 0x4000 | 1100000 | front IMX596 VDIG |
| L2P | 0x4100 | 1100000 | wide VDIG |
| L3P | 0x4200 | 2800000 | ultra OV8856 VANA |
| L4P | 0x4300 | 2800000 | macro GC02M1 VANA |
| L5P | 0x4400 | 2900000 | front VANA |
| L6P | 0x4500 | 1800000 | VIO for wide, front and ultra (plus EEPROMs) |
| L7P | 0x4600 | 2800000 (the sensor node asks 2.8-2.85 V) | wide VAF (DW9800V AF) |

### Discrete fixed regulators

| Name | GPIO | Voltage | vin | Consumer | DTS |
|---|---|---|---|---|---|
| camera_wide_vana_ldo | 13 (active-high) | 2.9 V | bob | wide VANA | 39211 |
| camera_wide_vana1_ldo | 22 (active-high) | 1.8 V | s5a | wide `cam_v_custom1` | 39224 |
| oled_dvdd_ldo | 69 (active-high, default high) | 1.2 V | bob | no phandle consumer; also `touch_vddio_vreg`/`disp_vddio_vreg` on the same GPIO 69 | 39167, 38937 |
| display_panel_avdd | 61 | 5.5 V | – | secondary DSI only, **disabled** | DTBO |

---

## 2. Keys

| Key | Source of the signal | Details | DTS |
|---|---|---|---|
| Power | PM8150 PON kpdpwr (`pon_1`) | KEY_POWER 116, pull-up, s2 reset (s2-type 7) | 4185-4199 |
| Volume down | PM8150 PON RESIN (`pon_2`) | KEY_VOLUMEDOWN 114, pull-up | 4203-4205 |
| Volume up | `gpio_keys`: PM8150 GPIO6, GPIO_ACTIVE_LOW | KEY_VOLUMEUP 115, debounce 15 ms, wakeup; pinctrl `key_vol_up_default` (normal, input, pull-up, power-source 1) | 38911-38922, 4310 |

There is no Home key. `qcom,qbt_handler` (PM8150 GPIO1 finger-detect) is disabled (DTS:38928).

---

## 3. Display

### Path and panel

| Item | Value | SOURCE |
|---|---|---|
| DSI path | DSI0 `mdss_dsi_ctrl0@ae94000`, PHY0 `@ae94400`, single DSI, 4 lanes, `lane_map_0123`, cmd mode, `trigger_sw` DMA | DTS:30003+, 38858 |
| Panel node | `qcom,mdss_dsi_l11r_38_08_0a_dsc_cmd`, "xiaomi 38 08 0a cmd mode dsc dsi panel", OLED. The bootloader selects it on the cmdline (the stock default-panel is sim_video) | DTS:30003; ALOG cmdline |
| Resolution | 1080x2400, DSC 1.1: slice 540x8, 2 slices per packet, 8 bpc, 8 bpp, block prediction; topology 1:1:1 | DTS:30066-30234 |
| Timings | 60 Hz: HFP 16 / HBP 8 / HPW 8, VBP 560 / VFP 600 / VPW 32, transfer 14000 us<br>90 Hz: VBP 280 / VFP 300 / VPW 16, transfer 9500 us<br>120 Hz: VBP 8 / VFP 4 / VPW 4, transfer 7000 us<br>All modes: bit clock `0x4190ab00` = 1.1 GHz; PHY timings `00 24 0a 0a 26 24 0a 0a 06 02 04 00 1e 1a` | DTS:30066-30234 |
| Physical size | 69.5 x 154.6 mm in DTS (0x2b7 / 0x60a). DTBO says 70 x 155 mm | DTS:30025 |
| Reset | GPIO 12, active-low. Sequence `<0 12ms>, <1 10ms>`, powerdown delay 10 ms | DTS:30060, 30023 |
| TE | GPIO 66, function `mdp_vsync` (`sde_te_active`: 2 mA, pull-down); `te-pin-select 1`, te-using-te-pin | DTS:30059, 38867, 13280 |
| ESD | `mi,esd-err-irq-gpio` GPIO 51, rising edge (0x2001) | DTS:30045 |
| Panel pinctrl | `sde_dsi_active` muxes **GPIO 12 and GPIO 50** as gpio (8 mA, no bias). GPIO 50's role is not named | DTS:13217 |
| VDDIO | pm8150_l14 at 1.88 V (supply entry `vddio` 1880000, load 62 mA) | DTS:38869, 38803 |
| VCI | pm8150a_l11 at 3.0 V (supply entry `vci` 3000000, load 100 mA). Supply-entries node is shared with `k11a` (`dsi_panel_k11a_pwr_supply_vci`) | DTS:38870, 38816 |
| ELVDD/ELVSS | `lab-supply`/`ibb-supply` = PM8150L LAB@de00 / IBB@dc00, SWIRE-controlled (OLED). Linux does not need to drive them | DTS:38871-38872, 5600-5612 |
| DSI ctrl/PHY rails | vdda-1p2 = l9a (1.2 V); PHY vdda-0p9 = l5a (0.88 V); refgen | DTS:30551, 30636 |
| Backlight | DCS 0x51, 2 bytes, big-endian, 1..2047 (11-bit), init level 0x218. HAK writes `B7 4F` (Xiaomi 11-bit enable) before the first brightness write | DTS panel; HAK `drivers/display/munch_dsi.c` |
| Splash framebuffer | 0x9c000000, size 0x2300000; WoA simplefb 1080x2400, stride 4320, a8r8g8b8 | DTS:39439; WoA dts |

Notes:

- The DPU runs at 400 MHz at 120 Hz with an MMCX vote (HAK README).
- ALOG shows "DSI PLL(0) lock failed" with the alioth DT.

---

## 4. Touch

| Item | Value | SOURCE |
|---|---|---|
| Chip | **FocalTech FT3658U** (stock compatible `focaltech,fts`; Xiaomi driver `focaltech_3658u`, config selects FT3658U, app ID 0x56 0x52) | DTS:32871; HAK `drivers/input/hakios.munch_touch.c`; WoA `docs/pmos-touch.md` |
| Bus | QUP0 SE4 `spi@990000` (mainline spi4), CS0, `spi-max-frequency` 6 MHz | DTS:32852-32874 |
| SPI pinctrl | GPIO 8/9/10/11, function `qup4`, 6 mA, no bias (`qupv3_se4_spi_active`) | DTS:16628 |
| IRQ | GPIO 39. DT says 0x2008 (level-low); the Xiaomi driver actually uses falling edge + oneshot (WoA) | DTS:32876, 32884 |
| Reset | GPIO 33, active-low | DTS:32883 |
| Pinctrl | `ts_active` = GPIO 33 and 39, gpio, 8 mA, pull-up | DTS:18007 |
| Supplies | vdd = l10c (3.2 V by the driver); vcc_i2c/vio = l1c 1.8 V | DTS:32881-32882 |
| Coordinates | DT gives 10800x24000 (factor 10), but the driver uses `SUPER_RESOLUTION_FACOTR` 8, so raw coordinates are 8640x19200 | WoA |
| Protocol | FTS 5.x SPI: cmd, read/CRC control, BE length, 3 dummy bytes, data, CRC-16 (poly 0x8408, seed 0xffff); report at reg 0x01; firmware lives in the chip's flash (no download needed). Mainline: no upstream driver; WoA has `kernel-drivers/munch-ft3658u.c` | WoA, HAK |

---

## 5. Audio

### Speaker amplifiers and codec

| Block | Bus / controller | Addr | IRQ | Reset / enable | Supplies | Pinctrl | SOURCE |
|---|---|---|---|---|---|---|---|
| Speaker amp **top** ("RCV" in Android's config): NXP **TFA9874** (stock `nxp,tfa98xx`) | QUP0 SE3 `i2c@98c000` (i2c3), GPIO 119 SDA / 120 SCL, `qup3` | 0x34 | GPIO 113 (`smartpa_top_int_active`: pull-up, input) | reset GPIO 114, **active-high** ("active" state drives it low = running); `spk-sw-gpio` GPIO 127 (`spkr_2_sd_n`, output-high) | VBAT (none in DT) | smartpa_top_int / enable_top | DTS:32663-32674, 17878, 17910, 14720 |
| Speaker amp **bottom** ("SPK"): TFA9874 | same bus | 0x35 | GPIO 112 | reset GPIO 140, active-high | – | smartpa_bot_* | DTS:32678-32688, 17944, 17976 |
| Amp data link | **TERT MI2S** (LPASS MI2S2), SoC is master: SCK GPIO 133 (`mi2s2_sck`), WS 135 (`mi2s2_ws`), SD0 134 (`mi2s2_data0`), SD1 137 (`mi2s2_data1`). Stock `rx-lines = <2>` (SD1 for playback), `tx-lines = <1>` (SD0 for feedback). HAK: 16-bit stereo 48 kHz (0x34 left, 0x35 right), TDM slots set to 32 bit; the amps are "non-DSP", so protection runs in the ADSP; firmware `tfa98xx.cnt`. TFA revision **value** 0x0c74 is read from register 0x03 (it is not a register address) | | | | | tert_mi2s_*_active | DTS:34240-34247; HAK `drivers/audio/hakios.munch_amp.c`, `hakios.munch_speaker.c` |
| Codec | **WCD938x** over SoundWire: TX slave `reg <0x0d 0x1170223>` on `tx_swr_master`, RX slave `<0x0d 0x1170224>` on `rx_swr_master`; split-codec | – | – | reset GPIO 32 (`wcd938x_reset_active`, function `func2`, output-high), via `msm_cdc_pinctrl@32` | rxtx/io/buck = s4a 1.8 V; mic-bias = bob 3.296 V; micbias1-3 2750 mV | – | DTS:34708, 34746, 34831-34852, 38991, 14737 |
| LPASS macros | rx-macro@3200000, tx-macro@3220000, va-macro@3370000 (DMIC rate 600 kHz); **wsa-macro@3240000 disabled**, `qcom,wsa-max-devs = <0>`, so no WSA881x | | | | | | DTS:34680-34826, 34885 |
| Sound card | `qcom,kona-asoc-snd`, model "kona-mtp-snd-card". MBHC over USB-C (`msm-mbhc-usbc-audio-supported`); no 3.5 mm jack. `qcom,uart-audio-sw-gpio` = GPIO 159 (SBU UART/audio switch) | | | | | | DTS:34860-34892, 17810 |
| Microphones | HAK records via WCD938x ADC1 into TX decimator 0 | | | | | | HAK README |

### USB-C analog switch

| Block | Bus / controller | Addr | Notes | SOURCE |
|---|---|---|---|---|
| **FSA4480** (USB-C audio/SBU switch) | QUP1 SE11 `i2c@a8c000` (i2c11), GPIO 60/61 `qup11` | 0x42 | **enabled** on SE11. The copy on SE15 `i2c@884000` is **disabled** | DTS:33185, 33476, 16866 |

---

## 6. Haptics

| Item | Value | SOURCE |
|---|---|---|
| Chip | **Awinic AW86927**, confirmed working in HAK on SE15 at 0x5A with firmware `aw8697_haptic.bin` | HAK `configs/munch.config`, `device.conf` |
| Real node | QUP2 SE15 `i2c@884000` (i2c15), GPIO 44 SDA / 45 SCL `qup15`, `aw8697_haptic@5A` compatible **`awinic,awinic_haptic`** (multi-chip driver), carries `aw86927_*` properties (f0_pre 0x6a4 = 170.0 Hz, bst_vol 0x58, ...) | DTS:33556-33607, 17206 |
| Duplicate node | SE11 `i2c@a8c000/aw8697_haptic@5A` (`awinic,aw8697_haptic`, legacy aw8697 properties) is also `status = "ok"` and uses the same GPIOs. Treat it as a stale dual-source node: use only SE15 | DTS:33071-33101 |
| Reset | GPIO 130, active-low (`awinic_gpio_reset` = low, `_output_high` = run) | DTS:33558, 18103 |
| IRQ | GPIO 129 (pull-up, input), falling edge in practice | DTS:33559, 18135 |
| Supply | none in DT (VBAT) | – |
| Mainline | `awinic,aw86927` (drivers/input/misc/aw86927.c, recent upstream: verify the kernel version) | – |
| PMIC haptics | PM8150B `qcom,haptics@c000` has no `status` (enabled) but is very likely unpopulated; do not enable | DTS:5034 |

---

## 7. Battery, fuel gauge, charger, charge pumps

| Block | Bus / controller | Addr | IRQ / GPIO | Stock parameters | SOURCE |
|---|---|---|---|---|---|
| Fuel gauge **TI BQ27Z561** (`ti,bq27z561`; mainline bq27xxx has it) | QUP2 SE16 `i2c@888000` (i2c16), GPIO 48/49 `qup16` (shared with PM8008) | 0x55 | none | `charge-full-design` 4500000 µAh; `recharge-voltage` 4380 mV; `shutdown-delay-enable` | DTS:33765-33773, 17240; HAK `drivers/power/hakios.munch_battery.c` |
| Charger **PM8150B SMB5** (`qcom,qpnp-smb5`) | SPMI SID 2 | – | `vbus-disable-gpio` GPIO 46 (`usb_vbus_active`: output-high, pull-up) | See the next table | DTS:4670-4720, 17845 |
| Charge pump master: **TI BQ25970** `bq25970-master@66` / **Lion LN8000** `ln8000@51` (dual source; HAK probes BQ ID reg 0x13 = 0x10 or LN ID reg 0x00 = 0x42) | QUP2 SE15 `i2c@884000` (shared with AW86927; HAK serialises SE15 access) | 0x66 / 0x51 | GPIO 68, falling edge (`bq2597x_master_int_default`: pull-up, input) | BQ: bat-OVP 4550 mV (alarm 4525), bus-OVP 12000 mV, bus-OCP 3750 mA, die-therm 145 °C<br>LN: bat-OVP 4710 mV, bus-OVP 13000 mV, bus-OCP 3750 mA, `standalone-mode-master` | DTS:33691-33743, 17775; HAK `drivers/power/hakios.munch_cp.c` |
| Charge pump slave: `bq25970-slave@66` / `ln8000-secondary@51` | QUP1 SE11 `i2c@a8c000` | 0x66 / 0x51 | LN slave IRQ GPIO 64, falling edge; BQ slave has no IRQ | BQ: bus-OCP 3500 mA, die-therm 125 °C<br>LN: `standalone-mode-slave` | DTS:33191-33237 |
| SMB1390 | SE15 `smb1390_slave@18` "ok", but the master `@10` is disabled | | | Not used (`mi,use-bq-pump`) | DTS:33494, 33534 |

SMB5 and battery-profile limits:

| Parameter | Stock value | SOURCE |
|---|---|---|
| `qcom,fv-max-uv` | `"\0D\\"` = 0x00445C00 = **4480000** | DTS:4689 |
| `qcom,non-fcc-fv-max-uv` | 4450000 | DTS:4690 |
| `qcom,fcc-max-ua` | 12400000 (FFC via the charge pumps) | DTS:4688 |
| `qcom,usb-icl-ua` | 6200000 | DTS:4687 |
| `qcom,dc-icl-ua` | 1000000 | DTS:4691 |
| auto-recharge | 4380000 (named mv, value is in µV) | DTS:4692 |
| term current | -200 mA | DTS:4693 |
| warm / cool | 48.0 °C / 15.0 °C; `sw-jeita`, `step-charging` | DTS:4694-4697 |
| Watchdog bark | 16 s (HAK must pet it or charging stops) | DTS:4685; HAK README |
| Flags | `mi,support-ffc`, `mi,use-bq-pump`, `qcom,support-ext-fg` | DTS:4701-4705 |
| Battery profile | `qcom,battery-data/qcom,psyche`, `battery-type = "L10A_profile"`, batt-id 100 kΩ, **max-voltage 4490000**, fastchg 12400 mA | DTS:39115-39134 |
| JEITA FCC | -10..0 °C: 1.0 A<br>0.1-5 °C: 2.2 A<br>5.1-10 °C: 3.08 A<br>10.1-15 °C: 5.28 A<br>15.1-47.9 °C: 12.4 A<br>48-58 °C: 2.2 A<br>too-hot 60 °C, too-cold -10 °C | DTS:39120, 39124 |
| JEITA FV | 4.45 V up to 15 °C; 4.48 V at 15.1-47.9 °C; 4.09 V at 48-58 °C | DTS:39121 |
| Step charging (by VBAT) | 3.0-3.349 V: 1.0 A<br>3.35-4.2 V: 12.4 A<br>4.201-4.3 V: 8.22 A<br>4.301-4.4 V: 6.9 A<br>4.401-4.48 V: 5.58 A<br>Cold step: up to 4.2 V 1.0 A, 4.2-4.45 V 0.66 A | DTS:39122-39123 |

Without the charge pumps, the PM8150B buck alone is limited by HAK to FCC 3200 mA and FV 3600-4480 mV.

---

## 8. USB / Type-C

| Item | Value | SOURCE |
|---|---|---|
| Controller | `ssusb@a600000` / `dwc3@a600000`, `dr_mode = "drd"`, **`maximum-speed = "high-speed"`**; USB3 PHY is `usb_nop_phy`. Both QMP SS PHYs (`ssphy@88e8000` combo, `@88eb000`) are **disabled**, so the board is USB 2.0 only | DTS:18620-18651, 18701-18717, 18803-18815 |
| HS PHY | `hsphy@88e3000`: vdd = l5a, vdda18 = l12a, vdda33 = l2a | DTS:18687-18689 |
| Second controller | `ssusb@a800000` disabled | DTS:18762 |
| Type-C / PD | PM8150B typec + `qcom,usb-pdphy@1700` (vdd-pdphy = l2a, vbus = smb5-vbus, vconn = smb5-vconn). Mux/switch: FSA4480 on i2c11 @0x42 | DTS:4781-4783 |
| DP alt-mode | `qcom,usbplug-cc-gpio` GPIO 65 (`sde_dp_usbplug_cc_active`); no SS lanes, so effectively no DP | DTS:30410, 12924 |

---

## 9. Wi-Fi / Bluetooth (QCA6390)

| Item | Value | SOURCE |
|---|---|---|
| Wi-Fi | QCA6390 on **PCIe0** `qcom,pcie@1c00000` (`qcom,wlan-rc-num = <0>`) | DTS:8172-8208 |
| PCIe0 pins | PERST GPIO 79, CLKREQ GPIO 80 (`pci_e0`), WAKE GPIO 81 | DTS:10864-10867 |
| WLAN enable | WLAN_EN GPIO 20 (`cnss_wlan_en_active`: output-high, pull-up, 16 mA) | DTS:8175, 13181 |
| BT enable / sw-ctrl | BT_EN GPIO 21; SW_CTRL GPIO 124 | DTS:8176-8177 |
| Wi-Fi supplies | aon and dig = s6a 0.95 V; io = s4a 1.8 V; rfa1 = s5a 1.9 V; rfa2 = s8c 1.35 V | DTS:8194-8203 |
| BT supplies | `vendor/bt_qca6390`: reset GPIO 21, sw-ctrl GPIO 124; aon and dig s6a 0.95 V, rfa1 s5a 1.9 V, rfa2 s8c 1.35 V, **asd = l16a 3.0-3.3 V** | DTS:39547-39556 |
| BT UART | QUP0 SE6 `qcom,qup_uart@998000` (mainline uart6): CTS 16, RTS 17, TX 18, RX 19 (`qup6`); wake IRQ on GPIO 19; HAK runs 460800 baud | DTS:32559-32572, 12157-12237; HAK README |
| PCIe rails | vreg-1p8 (1.2 V!) = l9a, vreg-0p9 = l5a (0.88 V), cx | DTS:10870-10875 |
| Firmware | `fw-wifi`: `amss20.bin`, `m3.bin`, board files `bd_l11r.elf`, `bd_l11rgl.elf` (global SKU = munchg), `bd_l11rin.elf`, regdb; BT `htbtfw20.tlv`, `htnv20.bin` | munch-firmware/fw-* |

---

## 10. Modem (SDX55)

| Item | Value | SOURCE |
|---|---|---|
| Link | `qcom,mdm0` `qcom,ext-sdx55m` over **PCIe2** `qcom,pcie@1c10000` (MHI `esoc0`) | DTS:3649-3676, 11094-11100 |
| PCIe2 pins | PERST GPIO 85, CLKREQ GPIO 86 (`pci_e2`), WAKE GPIO 87 | DTS:11044-11047 |
| Control GPIOs | MDM2AP errfatal GPIO 1; MDM2AP status GPIO 3; AP2MDM errfatal GPIO 57; AP2MDM status GPIO 56 | DTS:3670-3673 |
| PMIC | PMX55 on SPMI SID 8/9 (`qcom,modem-reset`) | DTS:5650 |
| Firmware | `fw-modem/sdx55m/*` (sbl1, tz, qdsp6sw, ...); Sahara/BHI | – |
| Status | PCIe1 `@1c08000` is disabled (reference 11ad slot). HAK: X55 reaches mission mode, SIMs register on LTE (MHI/Sahara host from hackios-op8pro) | DTS:10992; HAK README |
| Other GPIOs | `md_testing_mode` status GPIOs 14 and 15 | DTS:39079 |

---

## 11. NFC

| Item | Value | SOURCE |
|---|---|---|
| Chip | NXP NCI, `qcom,nq-nci` (exact chip unknown; HAK reads CORE_RESET to identify SN100 or PN5xx) | DTS:32612 |
| Bus | QUP0 SE1 `i2c@984000` (i2c1), GPIO 4/5 `qup1`, `qcom,clk-freq-out` 1 MHz | DTS:32594-32609, 16146 |
| Address | 0x28 | – |
| GPIOs | IRQ GPIO 111 (pull-up); VEN GPIO 83; FIRM/DWL GPIO 110; CLKREQ GPIO 7 | DTS:32614-32623, 16194-16259 |

---

## 12. Sensors (behind SLPI; no direct-to-AP I2C sensors)

| Item | Value | SOURCE |
|---|---|---|
| SLPI | `qcom,ssc@5c00000`, pas-id 12, firmware "slpi", memory `pil_slpi_region@88c00000` (0x2f00000) | DTS:8046-8062 |
| Sensor list | From `munch-firmware/fw-sensors/.../config/sm8250_*.json`, platform "MUNCH". Bus type 0 = I2C, 1 = SPI on SSC QUPs; IRQ numbers are SSC/PDC numbers, **not** TLMM:<br>LSM6DSO accel+gyro: SPI inst 3, DRI irq 122<br>AK991x mag: I2C inst 1 @0x0e, irq 119<br>TCS3701 light/prox: I2C inst 5 @0x39, irq 126<br>BU27030 rear light: I2C inst 4 @0x38, irq 162<br>SX932x SAR: I2C inst 5 @0x2c, irq 91<br>SX933x SAR: I2C inst 5 @0x28, irq 120<br>All use VDDIO `/pmic/client/sensor_vddio` | munch-firmware/fw-sensors |
| Linux path | SLPI remoteproc + hexagonrpcd / libssc. HAK has light, accel, gyro, compass and rotation working through the SLPI | HAK README |

---

## 13. Cameras

### Controllers

| Item | Value | SOURCE |
|---|---|---|
| CCI0 | `qcom,cci@ac4f000`: M0 GPIO 101/102, M1 GPIO 103/104 (`cci_i2c`) | DTS:31010-31026 |
| CCI1 | `qcom,cci@ac50000`: M0 GPIO 105/106, M1 GPIO 107/108 | DTS:31262-31278 |
| Common | `cam_clk` = `titan_top_gdsc` (gdsc@ad0c144); camcc 0xad00000 | – |
| Mainline | No upstream drivers for OV64B40, IMX596, GC02M1 or DW9800V (verify); OV8856 is upstream | – |

### Sensors

Slave addresses (7-bit) are from HAK probes and the CamX module bins.

| Cell / role | Sensor (module vendor) | CCI / master | Addr (chip-ID reg = value) | CSIPHY | MCLK (TLMM pin = HW MCLK) | Reset (active-low) | Supplies (stock) | SOURCE |
|---|---|---|---|---|---|---|---|---|
| 0 wide | **IMX582** (Ofilm) or **OV64B40** (Sunny); OV64B40 is C-PHY per HAK | CCI0 M0 | 0x10 (0x0016 = 0x0582, or 0x300a = 0x5664) | 1 | GPIO 94 = MCLK0 (stock pinctrl label `munch_cam_sensor_mclk1`) | GPIO 93 | VIO PM8008 L6 1.8; VANA GPIO13 LDO 2.9 V; v_custom1 GPIO22 LDO 1.8 V; VDIG PM8008 L2 1.1 V; VAF PM8008 L7 2.8-2.85 V | DTS:31185-31215; HAK `drivers/camera/hakios.munch_camera.c`:729-877 |
| AF (wide) | DW9800V (`qcom,actuator@0`) | CCI0 M0 | 0x0c | – | – | – | VAF PM8008 L7 | DTS:31102; HAK:2156 |
| 3 macro | **GC02M1** (Ofilm/Sunny) | CCI0 M1 | 0x37 (module bin 0x6e 8-bit; 0xf0 = 0x02e0) | 0 | GPIO 95 = MCLK1, 19.2 MHz | GPIO 92 | VIO **pm8150_l7** 1.8; VANA PM8008 L4 2.8 V | DTS:31224-31250; HAK:11-24 |
| 1 front | **IMX596** (Ofilm/Sunny) | **CCI1 M1** (GPIO 107/108) | 0x10 (0x0016 = 0x0596) | 4 | GPIO 97 = MCLK3 | GPIO 109 | VIO PM8008 L6 1.8; VANA PM8008 L5 2.9; VDIG PM8008 L1 1.1 | DTS:31419-31445; HAK:731 |
| 2 ultra | **OV8856** (AAC/Sunny) | **CCI1 M0** (GPIO 105/106) | 0x36 (0x300b = 0x885a) | 2 | GPIO 96 = MCLK2 | GPIO 78 | VIO PM8008 L6 1.8; VANA PM8008 L3 2.8; VDIG **pm8150a_l3 1.21 V** | DTS:31454-31481; HAK:730 |

Notes:

- EEPROMs eeprom0-3 sit on the same masters (addresses not in DT).
- Stock `gpio-req-tbl-label` gives CAMIF_MCLK0 for wide, MCLK1 for macro, MCLK3 for front and MCLK2 for ultra. That agrees with the "pin - 94" mapping above.
- Module bins: `munch-firmware/fw-camera/com.qti.sensormodule.munch_*`.

---

## 14. Flash LED

| Item | Value | SOURCE |
|---|---|---|
| LED module | PM8150L `qcom,leds@d300` `qcom,qpnp-flash-led-v2` (SID 5); mainline `qcom,spmi-flash-led` | DTS:5321-5416 |
| Channels | flash_0 and flash_1 enabled: max 1500 mA, default 1000 mA<br>torch_0 and torch_1 enabled: max 500 mA, default 300 mA<br>channel 2 disabled | DTS:5321-5416 |
| Camera use | Every camera uses `camera-flash@0` = flash_0, torch_0, switch_0. HAK drives torch channel 0 only (12.5 mA steps, never over 300 mA) | DTS:39181-39187; HAK `drivers/camera/hakios.munch_torch.c` |

---

## 15. IR blaster

| Item | Value | SOURCE |
|---|---|---|
| Node | `ir-spi@0` (`ir-spi`; mainline `ir-spi-led`) on QUP0 SE2 `spi@988000` (spi2) | DTS:32805-32827 |
| Pins | GPIO 115-118, function `qup2`, 6 mA | DTS:16560 |
| Bus | max 19.2 MHz (0x124f800) | DTS:32826 |
| Supply / GPIO | none in DT | – |

---

## 16. Fingerprint (side-mounted, in the power key)

| Item | Value | SOURCE |
|---|---|---|
| Nodes | Two dual-source nodes, both `status = "ok"`:<br>`fingerprint_goodix` (`goodix,fingerprint`): vdd **l13a 3.0 V**<br>`fingerprint_fpc` (`fpc,fpc1020`): vdd **l5c 1.8 V** | DTS:39139-39157 |
| GPIOs | Both: reset GPIO 24 (`msm_gpio_reset`, low = reset), IRQ GPIO 23 (`msm_gpio_irq`, pull-down) | DTS:39140-39157, 18151, 18183 |
| Data path | SPI is TrustZone-owned (no Linux SPI node) | – |
| Secure apps | `gfmun` (Goodix, 32-bit) and `fpcmun` (FPC1511, 64-bit) on the modem partition, chosen by Android at runtime (`persist.vendor.sys.fp.vendor`) | stock munch_global_images_OS1.0.12.0.ULMMIXM_14.0, NON-HLOS.bin |
| Linux | Goodix works on the Xiaomi Pad 5 Pro 5G (same SoC, app `gfenu`, same IRQ GPIO) with out-of-tree drivers: https://github.com/wrobelda/goodix-fp-spi-linux (sensor driver, QSEECOM TEE driver, qsee-supplicant, libfprint branch). No equivalent known for FPC | – |
| Our unit | Goodix, module by Ofilm, 160 x 36 pixels, 25 samples per finger | tested |
| Messages | `gfmun` has the commands of `gfenu` but another layout: header 96 instead of 100 bytes, the block at the end of the IRQ message at 0x4fcc0 instead of 0x4fce4. The table is in `goodix-qsee-proto.c` (libfprint patch) | libgf_hal.so of the same ROM |
| Enrolling | `gfmun` accepts a token with only the challenge filled in, no signature by Android's gatekeeper needed | tested |
| Setup limit | `gfmun` lets the sensor be set up about 10 times per load, then INIT_FINISHED returns 1001 until it is loaded again. EXIT (1002) does not help. The libfprint driver therefore keeps the sensor set up between uses, and every start of fprintd loads the app again (35 loads in a row were fine) | tested |
| Files | The app writes calibration and encrypted templates through `qsee-supplicant` to `/var/lib/qsee-supplicant`; Android's own files stay untouched | tested |
| Beware | Never enable the sensor's SPI controller in Linux: it belongs to TrustZone, and touching it hangs the SoC (reported for the POCO F1) | https://github.com/yarons/beryllium_fpc |

---

## 17. Debug UART and SD card

| Item | Value | SOURCE |
|---|---|---|
| Debug console | QUP1 SE12 `qcom,qup_uart@a90000` (mainline **uart12**, `msm-geni-console`, `serial0`): GPIO 34 / 35, function `qup12`. Physical access is unknown (test pads) | DTS:32966-32979, 12439 |
| SBU UART | GPIO 159 is the UART/audio SBU switch enable (via FSA4480) | DTS:34892, 17810 |
| SD card | **none**. `sdhci@8804000` is disabled; its `cd-gpios` (GPIO 77) is in fact the PM8008 reset line | DTS:5866-5877 |

---

## 18. Reserved memory (stock) vs mainline `sm8250.dtsi`

Stock list: DTS:39283-39530. The mainline values are from upstream `sm8250.dtsi` (WoA deletes exactly the four mainline nodes marked "moved"; check against the target kernel tree).

| Region | Stock base | Stock size | Mainline | Action |
|---|---|---|---|---|
| hyp | 0x80000000 | 0x600000 | same | – |
| xbl_aop (stock node name says @80700000) | **0x80600000** | **0x260000** | 0x80700000 / 0x160000 | **override** |
| cmd-db | 0x80860000 | 0x20000 | same | – |
| xbl_uefi_log | 0x80880000 | 0x14000 | absent | **add** |
| smem | 0x80900000 | 0x200000 | same | – |
| removed | 0x80b00000 | 0x5300000 | same | – |
| pil_camera | 0x86200000 | 0x500000 | same | – |
| pil_wlan_fw | 0x86700000 | 0x100000 | same | – |
| pil_ipa_fw | 0x86800000 | 0x10000 | same | – |
| pil_ipa_gsi | 0x86810000 | 0xa000 | same | – |
| pil_gpu | 0x8681a000 | 0x2000 | same | – |
| pil_npu | 0x86900000 | 0x500000 | same | – |
| pil_video | 0x86e00000 | 0x500000 | same | – |
| pil_cvp | 0x87300000 | 0x500000 | same | – |
| pil_cdsp | 0x87800000 | 0x1400000 | same | – |
| pil_slpi | 0x88c00000 | **0x2f00000** | 0x1500000 | **override size** |
| pil_adsp | **0x8bb00000** | **0x2500000** | 0x8a100000 / 0x1d00000 | **move** |
| pil_spss | **0x8e000000** | 0x100000 | 0x8be00000 | **move** |
| cdsp_secure_heap | **0x8e100000** | 0x4600000 | 0x8bf00000 | **move** |
| cont_splash | 0x9c000000 | 0x2300000 | absent | **add** (simplefb) |
| dfps_data | 0x9e300000 | 0x100000 | absent | **add** |
| disp_rdump (node named @9c000000) | 0xb0400000 | **0x1000000** | absent | **add** (WoA reserves only 0x200000) |
| Dynamic CMA pools | adsp 12 MiB, sdsp 8 MiB, cdsp 4 MiB, mem_dump 40 MiB, sp 16 MiB, user_contig 16 MiB, qseecom 20 MiB, qseecom_ta 16 MiB, secure_display 164 MiB, cnss_wlan 20 MiB, linux,cma 32 MiB, mailbox 128 KiB | | – | Linux-only, optional |

Notes:

- There is no MPSS carve-out: the modem is an external SDX55.
- WoA also reserves 0xb0000000 (0x100000, "old ramoops") and 0xffc00000 (0x20000). Neither is in this stock DTS.
- Stock memory node: `0x80000000 + 0x3bb00000` and `0xc0000000 + 0x1c0000000`, an 8 GB layout. The bootloader rewrites it per RAM SKU (WoA uses a 6 GB layout).

### Remoteprocs (stock pas-id / firmware name)

| Remoteproc | pas-id | Firmware | DTS |
|---|---|---|---|
| ADSP `qcom,lpass@17300000` | 1 | "adsp" | 7329-7335 |
| CDSP `turing@8300000` | 18 | "cdsp" | 7355-7361 |
| SLPI | 12 | "slpi" | – |
| SPSS | 14 | "spss" | – |
| IPA | 15 | "ipa_fws" | 7025 |
| GPU zap | – | `a650_zap.mdt` | fw-gpu |

---

## 19. TLMM pins used by munch (quick reference)

| GPIO | Use |
|---|---|
| 1, 3 / 56, 57 | SDX55 MDM2AP errfatal, status / AP2MDM status, errfatal |
| 4, 5 | i2c1 (NFC) |
| 7 | NFC CLKREQ |
| 8-11 | spi4 (touch) |
| 12 | panel reset |
| 13 | wide VANA LDO enable |
| 14, 15 | md_testing_mode (ant2/ant5 ctrl) |
| 16-19 | uart6 (BT) |
| 20 | WLAN_EN |
| 21 | BT_EN |
| 22 | wide VANA1 LDO enable |
| 23, 24 | FP IRQ, reset |
| 32 | WCD938x reset |
| 33 | touch reset |
| 34, 35 | uart12 debug |
| 39 | touch IRQ |
| 44, 45 | i2c15 (haptic, CP master) |
| 46 | VBUS disable |
| 48, 49 | i2c16 (fuel gauge, PM8008) |
| 50 | in panel pinctrl, role unknown |
| 51 | panel ESD IRQ |
| 60, 61 | i2c11 (FSA4480, CP slave) |
| 64 | LN8000 slave IRQ |
| 65 | DP usbplug-cc |
| 66 | panel TE |
| 68 | CP master IRQ |
| 69 | OLED DVDD 1.2 V LDO enable |
| 77 | PM8008 reset |
| 78 | ultra reset |
| 79-81 | PCIe0 |
| 83 | NFC VEN |
| 84 | PM8008 IRQ |
| 85-87 | PCIe2 |
| 92 | macro reset |
| 93 | wide reset |
| 94-97 | MCLK0-3 |
| 101-108 | CCI |
| 109 | front reset |
| 110 | NFC FIRM |
| 111 | NFC IRQ |
| 112, 113 | TFA bot / top IRQ |
| 114 | TFA top reset |
| 115-118 | spi2 (IR) |
| 119, 120 | i2c3 (TFA) |
| 124 | QCA6390 SW_CTRL |
| 127 | TFA spk-sw |
| 129 | haptic IRQ |
| 130 | haptic reset |
| 133-135, 137 | TERT MI2S |
| 140 | TFA bot reset |
| 159 | SBU UART/audio switch |

Not in stock: BD, PMOS and WoA all use `gpio-reserved-ranges = <28 4>, <40 4>`. Stock declares none; these ranges are presumably the TZ-owned QUP pins (FP/eSE SPI). Keep them reserved: touching TZ pins resets the SoC.

---

## 20. Conflicts between sources

1. **Touch chip.** FT3658U (stock Xiaomi driver config, HAK, WoA) vs "FT8756" (the alioth kernel's `ft8756-spi` probes and reports input on munch). They share the FTS SPI framing; the silicon is FT3658U (app ID 0x56 0x52). The ALOG line "Interrupts GPIO: 0xa6" is a Linux GPIO/IRQ number, **not** the TLMM pin: the IRQ is TLMM **39** and reset is TLMM 33. Two more details:
   - Stock flags the IRQ level-low (0x2008); the Xiaomi driver requests falling edge.
   - The legacy `pmx_ts_active/ts_active` node (GPIO 38/39, DTS:12625) is a stale reference-board node. The referenced one is `ts_active` (33/39, DTS:18007).
2. **Haptics.** Two `aw8697_haptic@5A` nodes are both "ok": SE11 (`awinic,aw8697_haptic`) and SE15 (`awinic,awinic_haptic`, with aw86927 properties). They share GPIO 129/130. HAK proves the chip is an AW86927 on SE15.
3. **FSA4480.** Munch has it on SE11 (`i2c@a8c000`, enabled). The SE15 copy is disabled. Alioth-derived DTs put it on i2c15, hence ALOG "fsa4480 15-0042: FSA4480 not found".
4. **Speaker amps.** Alioth uses CS35L41 at 0x40/0x41 on i2c3 (ALOG "cs35l41 3-0040 ... OTP_BOOT_DONE" failures). Munch has TFA9874 at 0x34/0x35 on the same bus. The pinctrl names `cs35l41_int_speaker*` (GPIO 113/112) are leftovers, but the IRQ pins coincide with the TFA IRQs.
5. **Cameras.**
   - The HAK camera header comment says front = "CCI 1 master 0 on 105/106". HAK code (`front_probe` 107/108) and stock both say front = CCI1 **M1** and ultra = CCI1 **M0**.
   - The stock MCLK pinctrl labels are permuted (`munch_cam_sensor_mclk1` = GPIO 94 = HW MCLK0). Use the pin numbers.
   - The wide sensor is dual-sourced (IMX582 / OV64B40), and so is the macro (Ofilm/Sunny GC02M1).
6. **Panel modes.** munch.dts (merged DT) has **60/90/120 Hz** and 69.5x154.6 mm. `dtbo.img` has only **60/120 Hz** and 70x155 mm. They are from different builds; munch.dts is preferred, and the 90 Hz mode is extra.
7. **Regulators in community DTs (BD/PMOS) vs stock.** Fix these before using any of those DTs:
   - L13A: refs 3.304 V, stock **3.0 V**
   - L5C: refs 1.8-2.8 V, stock **1.8 V fixed**
   - L3C max: refs 1.2 V, stock 1.21 V
   - L4C, L7A, L10A, L15A: missing from the refs
   - PM8008 L1P: refs 1.056 V, stock **1.1 V**
   - PM8008 L2P: refs 1.104 V, stock 1.1 V
   - PM8008 L3P: refs 2.704 V, stock **2.8 V**
   - PM8008 L5P: refs 2.8 V, stock **2.9 V**
   - PM8008 L7P: refs 2.8-2.9 V, stock 2.8 V
   - Refs define `vreg_s6c_0p88`, but in stock S6C is the **EBI ARC level** (`ebi.lvl`). Do not expose it as a voltage regulator.
8. **PM8009.** The stock tree defines PM8009 (SPMI 0xa/0xb and RPMh `smpf`/`ldof`, which is the reference-board camera PMIC), but **no consumer** uses it. Munch cameras use the I2C PM8008. Do not add `pm8009-rpmh-regulators`.
9. **Reserved memory.** WoA's `disp_rdump` is 0x200000 vs stock 0x1000000. WoA adds 0xb0000000 and 0xffc00000, which are not in this stock DTS. Otherwise WoA, BD and PMOS agree with stock on xbl_aop, slpi, adsp, spss and cdsp_secure_heap.
10. **USB.** Alioth-style DTs enable QMP SuperSpeed. Munch stock is **high-speed only** (SS PHYs disabled, nop USB3 PHY).
11. **HAK status.** device.conf (19 Nov) says sensors are "missing" and cellular "missing"; README (30 Nov) says sensors work and the modem reaches mission mode. README is newer.
12. **TFA "0x0c74".** This is the revision **value** read from register 0x03, not a register address.
13. **Dual-source charge pumps and fingerprint.** BQ25970 vs LN8000 at the same bus position, and Goodix vs FPC with different rails (L13A 3.0 V vs L5C 1.8 V). This unit has Goodix; the charge pump is unknown, HAK probes the charge pump at runtime.

---

## Open questions

1. GPIO 50: muxed in `sde_dsi_active` together with panel reset. Is it a panel power enable (e.g. DVDD), and must it be driven?
2. OLED DVDD 1.2 V LDO (GPIO 69): no consumer phandle in stock. Does the panel need it toggled, or is it left on by the bootloader?
3. Which NFC chip is fitted (SN100 vs PN557)? This decides between the mainline `nxp-nci` driver and a vendor driver.
4. Which charge pump (BQ25970 vs LN8000) is on the target unit? (The fingerprint sensor is Goodix, on L13A.)
5. Mainline drivers: TFA9874 support in `tfa989x`, AW86927 upstream version, LN8000/BQ25970 (likely none), FT3658U (WoA out-of-tree). All need checking against the target kernel.
6. Is the second flash/torch channel (flash_1/torch_1, enabled in stock) wired? Is the rear flash a single LED or a dual-CCT LED?
7. CCI slave addresses of the EEPROMs are not in the DT (they are in the CamX module bins).
8. TZ-reserved GPIO ranges: stock declares none. Confirm `<28 4>, <40 4>` from the refs against munch-s-oss pinctrl / TZ config.
9. Is the debug UART (uart12, GPIO 34/35) physically reachable, or only via the SBU switch (GPIO 159 + FSA4480)?
10. Is the PM8150B PMIC haptics block (`haptics@c000`, enabled in stock) populated? Assumed not.
