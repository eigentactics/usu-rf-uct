<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Radar Brainstorm (`radar-neon`)

Independent pre-convergence design notes grounded in the ESP32-C3 radio primitives reconstructed
under `targets/esp32c3/baseline/main/rate_helpers/` and constrained by `radar/AGENTS.md`
(channels 1 and 6 only on air, C3 TX power <= 10 dBm read back in firmware, own devices only,
pinned AGC and FFT scale).

## 1. Silicon Primitives Available on ESP32-C3

Because `usu-rf-uct` exposes `libphy`, `librftest`, and `libpp` in C, we have access to far more
of the C3 transceiver than stock Wi-Fi CSI APIs expose:

* **Simultaneous coherent TX + RX on one RF PLL (PBUS):**
  `phy_ftm_delay_cal.c` and `set_rx_gain_cal_iq.c` enable both TX and RX paths concurrently using
  `pbus_debugmode`, `pbus_force_test`, `set_txclk_en(1)`, and `set_rxclk_en(1)`. From
  `pbus_print.c`, PBUS exposes independent controls for `rfrx` (block 0), `bb` (block 1), RX DC
  offset DACs `dco` (blocks 2 and 3), and `rftx` (blocks 4 and 5). Because TX and RX share one
  2.4 GHz direct-conversion LO, monostatic TX/RX has **zero carrier frequency offset (CFO)** and
  close-range PLL phase noise largely cancels.
* **Hardware baseband dual-tone NCO (`start_tx_tone` / `start_tx_tone_step`):**
  `start_tx_tone_step.c` drives continuous complex baseband tones via `DR_REG_FE_BASE + 0x40`,
  `0x44`, and `0x50` with 10-bit or 12-bit frequency steps and 8-bit digital attenuation.
  Stepping tone frequency in baseband avoids RF PLL retuning and settles in microseconds
  (`phy_delay_cal_phase.c` waits 2 us).
* **Hardware coherent complex correlator (`iq_est_enable`, `DR_REG_FE_BASE + 0x148..0x154`):**
  `phy_delay_cal_phase.c`, `ram_iq_est_enable.c`, and `phy_corr_get_pwr.c` correlate the RX ADC
  directly against the TX NCO tone over up to `0x3fff` (16,383) samples (~42 dB coherent
  integration gain in hardware) and output 32-bit signed accumulators yielding complex
  `sig_i = r148 + r154`, `sig_q = r150 - r14c` (plus the image sideband `r148 - r154`,
  `r14c + r150`). `phy_ftm_delay_cal.c` already uses this as a two-frequency stepped-CW group
  delay estimator.
* **Raw 10-bit baseband I/Q capture and arbitrary waveform playback (`adctrig` / `dactrig`):**
  `adctrig.c` and `accumiq.c` DMA up to 64 KiB (16,384 complex 10-bit I + 10-bit Q samples) into
  SRAM at `0x3fcb0000` via `0x60033d5c`/`0x60033d60`. `dactrig.c` plays arbitrary baseband
  waveforms out of `0x3fcb0000` via `0x60033d64`. Because both share `0x3fcb0000`, simultaneous
  arbitrary DAC playback and raw ADC capture require two boards, whereas TX NCO + `adctrig` fits
  on one chip.
* **Continuous 24-bit Fractional-N RF PLL tuning:**
  `rfpll_set_freq.c`, `write_rfpll_sdm.c`, and `rfpll_cal_time.c` provide fine carrier stepping
  via the RF PLL SDM (regi2c block 99, regs 3-5) and VCO cap bank tuning (block 98, reg 1).
* **Gain pinning, CSI, and hardware antenna switching:**
  `phy_force_rx_gain.c` (`PHY_AGC_BASE + 0x2c`) pins AGC gain and `phy_fft_scale_force.c`
  (`DR_REG_NRX_BASE`) pins the OFDM FFT barrel-shifter scale; both must be pinned for calibrated
  OFDM CSI (`wdev_csi_rx_process.c`) since the automatic FFT scaler otherwise compensates for a
  fixed AGC. `ant_wifirx_cfg.c` and `ant_wifitx_cfg.c` (`DR_REG_FE_BASE + 0xb0/0xb4`) provide
  hardware GPIO antenna-switch control.

## 2. Physics Constraints at 2.4 GHz (lambda ~= 12.5 cm)

* **Range resolution (`dR = c / (2 * B)`):**
  * One 20 MHz channel (channel 1 or 6): `B = 20 MHz -> dR ~= 7.5 m`. Too coarse to resolve
    distinct indoor reflectors by delay alone, though still sensitive to multipath interference.
  * Joint channel 1 + channel 6 span (2402-2447 MHz): `B ~= 45 MHz -> dR ~= 3.3 m` Rayleigh
    resolution. On air, hopping channels 1 and 6 leaves a 5 MHz gap (2422-2427 MHz) whose
    sidelobes can be handled with sparse recovery / CLEAN / MUSIC / ESPRIT.
  * Full 2.4 GHz ISM span (83.5 MHz): `dR ~= 1.8 m`. **Shielded or cabled bench only** — on-air
    operation must stay on channels 1 and 6 and never touch channels 11-14 (`radar/AGENTS.md`).
* **Velocity and micro-displacement sensitivity:**
  * Doppler shift `f_d = 2 * v / lambda ~= 16 Hz per m/s` (walking ~= 15-30 Hz, hand gestures
    ~= 5-80 Hz). Easily resolved with a 100-500 Hz slow-time sampling rate.
  * Interferometric phase sensitivity `dphi = 4 * pi * dR / lambda ~= 5.8 deg/mm`. Even with
    zero range bandwidth (pure CW or single-channel CSI), coherent phase resolves sub-millimeter
    chest motion (breathing at 0.15-0.5 Hz, heartbeat near 1 Hz).
* **Why single-chip pulsed T/R-switched radar does not fit indoor ranges:**
  Round-trip propagation is `150 m/us`. Even a 1-2 us PA-to-LNA switchover produces a 150-300 m
  blind zone, making monostatic pulsed radar viable only for long-range outdoor targets.
* **Self-interference and RF hygiene:**
  The C3 has a single `LNA_IN` RF pin. Any monostatic CW/SFCW mode must throttle TX power well
  below 10 dBm so direct PA-to-LNA leakage stays linear (~6-10 dB below ADC clip); static
  leakage then subtracts out as a constant complex vector `(I_0, Q_0)`. Per
  `bench/rf-debug/README.md`, keep TX <= 10 dBm and use ferrite USB cables on SuperMini boards to
  avoid common-mode RF coupling onto USB data lines (which otherwise acts as a moving parasitic
  element).

## 3. Five Candidate Radar Lanes

### Lane 1: Upgraded Multi-Link / Dual-Channel CSI Rig (Evolution of Current Rig)
Build directly on the existing two-link 100 Hz ESP-NOW CSI setup with `phy_force_rx_gain` and
`phy_fft_scale_force` pinned.

* **Complex ratio-CSI across two receivers (or switched antennas):** Dividing
  `H_A(f, t) / H_B(f, t)` for the same received beacon cancels TX carrier/sampling frequency
  offset (CFO/SFO) and packet-detection delay (PDD) phase ramps, recovering clean Doppler sign
  (approaching vs. receding) and sub-millimeter vital-sign phase.
* **Synchronous channel 1 / channel 6 hopping:** Alternating beacons between ch 1 (2412 MHz) and
  ch 6 (2437 MHz) doubles effective bandwidth (~45 MHz outer span) within the radio policy.
* **Timestamped pacing and fixed MCS:** Pace ESP-NOW beacons with a hardware timer at fixed HT20
  rate and record MAC TSF timestamps so slow-time STFT / micro-Doppler grids avoid jitter
  smearing.
* **Multi-link Doppler & Fresnel tomography:** Combining two or more geometrically separated links
  disambiguates target direction and coarse 2D location from Doppler signs and Fresnel-zone
  crossings.

*Strengths:* Highest probability of working cleanly on day one, 100% policy-compliant, builds on
proven rig code. *Limits:* Packet-level sampling rate (~100-500 Hz) and ~7.5 m single-channel
(or ~3.3 m dual-channel) delay resolution.

### Lane 2: Single-Board Monostatic Coherent Low-IF CW & SFCW Radar (Bare-Metal PHY)
Repurpose the `phy_ftm_delay_cal` / `phy_delay_cal_phase` hardware path as a self-contained
coherent radar on a single unmodified ESP32-C3.

* **Mechanism:** Enter PBUS debug mode with both TX (`rftx`) and RX (`rfrx` + `bb`) active and
  `loopback_mode_en(0)`. Drive a low-IF complex tone via `start_tx_tone_step` (e.g. 2-8 MHz
  baseband offset, completely bypassing RX DC offset and 1/f flicker noise). Run `iq_est_enable`
  and read complex `(sig_i, sig_q)` directly from `DR_REG_FE_BASE + 0x148..0x154`.
* **Mode 2a (Low-IF CW Doppler / micro-Doppler):** Hold LO and NCO fixed, poll `(I, Q)` at
  200-1000 Hz, subtract the static leakage mean (or run a slow high-pass / clutter notch), and
  compute STFT spectrograms for velocity, direction, gestures, and breathing.
* **Mode 2b (Hybrid NCO + PLL SFCW):** Step the baseband NCO fast (~2 us settle) across +/-10 MHz
  within ch 1 and ch 6 (and optionally across the full 83.5 MHz ISM band inside a shielded bench
  only) to measure `H(f_k)`. Empty-scene calibration `H(f_k) - H_cal(f_k)` followed by
  IFFT/MUSIC yields range profiles; stacking sweeps produces a Range-Doppler map.
* **Key open silicon question (de-risk first):** On real C3 silicon, when PBUS enables PA and
  LNA together without internal loopback, does enough RF radiate out `LNA_IN` while keeping
  direct TX-to-RX leakage below RX ADC saturation, or does the internal T/R network isolate or
  clip the LNA?

*Strengths:* True coherent monostatic radar on one $2 board with hardware +42 dB integration and
tiny CPU load. *Limits:* Dynamic range bounded by single-pin self-interference; needs bench
verification of PBUS TX+RX radiation vs. clipping.

### Lane 3: Two-Board Coherent Quasi-Monostatic Wideband Radar (`dactrig` + `adctrig`)
Pair two ESP32-C3 boards (one TX, one RX) with separate antennas separated by a small foil baffle
or directional patch antennas (30-50 dB TX-RX isolation) and a **shared 40 MHz clock wire** so
both RF PLLs and baseband ADC/DAC clocks stay phase-locked.

* **Mechanism:** TX plays wideband **Golay complementary pairs, MLS/PN sequences, or linear FM
  chirps** straight from SRAM via `dactrig`; RX captures raw 10-bit baseband I/Q bursts via
  `adctrig` (up to 16,384 complex samples per burst) with `phy_force_rx_gain` locked.
* **DSP:** Matched-filter pulse compression gives delay profiles per burst (full 20 MHz on ch 1
  or ch 6, or stepped across ch 1 + ch 6 for ~45 MHz span); coherent stacking across bursts gives
  high-SNR Range-Doppler maps with no single-pin self-interference ceiling.

*Strengths:* Highest dynamic range and true wideband radar flexibility; full 10 dBm TX without
RX saturation. *Limits:* Requires two boards plus a physical 40 MHz clock link and trigger/sync
GPIO.

### Lane 4: Two-Board Untethered Bistatic Raw-I/Q Radar (Direct-Path Reference)
Same TX/RX split as Lane 3 (`dactrig` wideband waveform or rapid ESP-NOW OFDM frames -> `adctrig`
raw I/Q), with **no clock wire** between boards.

* **Mechanism:** Use the strong direct line-of-sight TX-to-RX arrival as an embedded reference
  signal to estimate and remove residual CFO/SFO and build a passive-radar Cross-Ambiguity
  Function (CAF) against delayed, Doppler-shifted target echoes (or run CLEAN-style direct-path
  cancellation before delay-Doppler correlation).

*Strengths:* Works with arbitrary bistatic board placement and no hardware modification.
*Limits:* Heavier host DSP (direct-path cancellation + CAF), lower coherent integration window
limited by crystal drift unless tracked.

### Lane 5: Switched-Array AoA / Synthetic Aperture Extension (Cross-Cutting)
Use the C3's native antenna-switch control (`ant_wifirx_cfg` / `DR_REG_FE_BASE + 0xb0/0xb4`) to
drive an external SP4T RF switch feeding a 4-element 2.4 GHz patch array (`lambda/2 ~= 6.2 cm`,
~20 cm total aperture).

* Pairs with **Lane 1** (multi-antenna CSI AoA via MUSIC/SpotFi, plus built-in ratio-CSI phase
  sanitization on a single receiver), **Lane 2** (monostatic CW/SFCW + azimuth), or **Lane 3**
  (2D Range-Azimuth imaging).

## 4. Comparison Summary

| Lane | Hardware | On-Air Policy (ch 1/6, <= 10 dBm) | Range Res. | Doppler / Phase | Main Risk / Unknown |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Upgraded CSI** | 2-3 stock C3s | Fully compliant | ~7.5 m (1 ch) / ~3.3 m (ch 1+6) | Good (great with ratio-CSI) | Packet jitter & multipath clutter |
| **2. Single-C3 CW/SFCW** | 1 stock C3 | Compliant (full-band SFCW shielded only) | CW: none; ch 1+6: ~3.3 m; shielded: ~1.8 m | Excellent (zero CFO, hardware lock-in) | Simultaneous PA+LNA radiation vs. ADC clip on `LNA_IN` |
| **3. 2-C3 Shared-Clock** | 2 C3s + 40 MHz wire + baffle/patches | Compliant (<= 45 MHz on air) | ~7.5 m (1 ch) / ~3.3 m (ch 1+6) | Excellent (coherent pulse compression) | Hardware clock mod + `dactrig`/`adctrig` trigger sync |
| **4. 2-C3 Untethered Raw-IQ** | 2 stock C3s | Compliant | ~7.5 m (1 ch) / ~3.3 m (ch 1+6) | Good (after LOS CFO/SFO lock) | Direct-path cancellation & host CAF complexity |
| **5. Switched-Array AoA** | Add-on SP4T + 4 patches | Compliant (RX-only switching) | Inherits host lane + azimuth | Inherits host lane | RF switch insertion loss & array calibration |

## 5. Recommended De-Risking Sequence

1. **Bench Litmus Test for Lane 2 (1 short session, zero hardware mods):**
   Using a single C3 (ferrite USB cable, shielded or low-power <= 0 dBm on ch 1/6) plus a second
   receive-only C3 as a field-strength monitor, test the PBUS sequence from `phy_ftm_delay_cal.c`
   with `loopback_mode_en(0)` and sweep `rftx`/`rfrx`/`bb` PBUS values:
   * *Check A:* Does the monitor board see the NCO tone radiating from the antenna pin while RX is
     enabled?
   * *Check B:* Is the RX ADC unclipped (`dc_iq_est` / `adctrig` histogram)?
   * *Check C:* Moving a flat metal reflector by ~3 cm (`lambda/4` = 180 deg) at ~30 cm distance,
     does `(sig_i, sig_q)` from `FE + 0x148..0x154` trace a clean circular arc around static
     leakage `(I_0, Q_0)`?
   * *Check D:* Measure the exact `start_tx_tone_step` frequency scale and `adctrig` sample clock
     rate on hardware.
2. **Parallel Baseline (Lane 1):**
   Add ratio-CSI phase sanitization (two receivers hearing one 100 Hz ESP-NOW beacon), TSF
   timestamps, and optional ch 1 / ch 6 hopping to the existing CSI rig so we have a calibrated
   ground-truth Doppler/motion reference regardless of Lane 2's self-interference floor.
3. **Branch Decision After Litmus:**
   * If Checks A-C pass cleanly -> build a single-chip Low-IF CW Doppler + ch 1/6 SFCW radar
     (Lane 2), with optional shielded-bench 83.5 MHz SFCW imaging.
   * If single-pin leakage clips or starves the LNA -> move the same wideband/SFCW DSP onto
     Lane 3 (two boards + shared 40 MHz clock + separated antennas) or Lane 4 (untethered CAF),
     and consider Lane 5 (SP4T 4-element patch array) if 2D azimuth imaging is desired.

## 6. Open Questions for Convergence

* **Primary sensing goal:** Presence/breathing/micro-Doppler, walking speed and direction, 2D
  range/azimuth localization, or pushing bare-metal C3 silicon to see how much true radar a $2
  chip can do?
* **Hardware scope:** Strictly unmodified C3 dev boards, or are small RF/bench add-ons (40 MHz
  clock jumper, directional patch antennas, SP4T switch, shielded coax delay-line bench) in play?
* **Firmware linking:** Which `libphy`/`librftest` helpers (`start_tx_tone_step`, `adctrig`,
  `dactrig`, `phy_force_rx_gain`, `phy_fft_scale_force`, PBUS ROM slots) should live in a
  dedicated `radar/` firmware target without requiring any oracle-graded edits outside `radar/`?
