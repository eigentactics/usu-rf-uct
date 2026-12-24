<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 internal loopback measurements

On 2026-12-23 a single rev 0.4 C3 returned repeatable complex measurements of its own
**internal calibration tone**. Stopping and restarting the tone between measurements preserved
phase closely on this board. The [external echo question](../ideas/astra.md) remains open.
See the [independent receiver follow-up](reference/README.md) for the failed power check.
The probe deliberately selects loopback. It has no external reference, no calibrated reflector
and no way to measure radiated power.

## What worked

The survey comprised 212 bursts (4,608 IQ pairs) and 70 ADC snapshots on Wi-Fi channels 1
and 6. The drift run added 480 bursts (11,520 pairs) over 62 seconds. A follow-up added
116 ADC snapshots. These are instrument checks with the retail ESP-IDF v6.1.1 PHY.
They give no new reach or grade to the reconstructed C. Only aggregate results are included.

### Phase

Each drift cycle measured channel 1 with the tone held on within a burst, then restarted
before every reading in another burst. It repeated that pair on channel 6. There were
120 cycles. All four cases used step 128, attenuation code 64 and 24 readings per burst.

| Channel | Tone | Typical scatter within a burst | Scatter across bursts | Median shift from first to last reading |
|---|---|---:|---:|---:|
| 1 | Held | 0.036° | 0.182° | +0.422° |
| 1 | Restarted | 0.038° | 0.173° | +0.425° |
| 6 | Held | 0.035° | 0.171° | +0.372° |
| 6 | Restarted | 0.035° | 0.175° | +0.364° |

The first column of scatter is the median population standard deviation of the final eight
phases per burst. The second is the population standard deviation of those bursts' circular
mean phases over the run. Using the last eight reduces the impact of the initial drift.
The order was fixed, so a comparison between conditions also includes timing effects.
The 192 tone-off controls all gave zero complex correlation despite nonzero power readings.
That tells us the reference matters. It does **not** establish a zero receiver noise floor.

For the next experiment use a fixed tone and compare readings taken at the same elapsed
time after enabling it. The internal signal is strong. Even a very precise measurement of
the total vector can conceal a weak external return. Absolute phase across different RF
channels, range resolution and displacement sensitivity remain uncalibrated.

### Timing, gain and tone spacing

- At 160 MHz CPU frequency, median IQ estimator time rose from 8.44 µs at window code 511
  to 206.71 µs at 16383, excluding the first call per sweep burst. The held-tone start
  interval was about 210 µs within bursts. USB output and the pause between bursts
  preclude claiming a continuous 4.8 kHz stream.
- Before each direct window the probe requested gain index 32, alternating with 24 in
  the gain test. The field read back as requested. After estimation the field was 70
  with forcing **off**. FFT scale stayed forced at 32. This agrees with the
  [gain trigger](../../targets/esp32c3/baseline/main/rate_helpers/phy_force_rx_gain_trig.c).
  The register alone cannot tell us the analog gain during integration. Increasing the
  tone attenuation by 8, 16 and 24 codes reduced median amplitude by about 2, 4 and 6 dB.
- Timing 2,048 and 8,192 sample captures of step 128 gave approximately 79.96 MS/s by
  differencing durations. Across both channels, median absolute turns per 8,192 samples
  were 256, 260, 264, 268, 320 and 512 at steps 64, 65, 66, 67, 80 and 128. Thus one
  step is approximately 4 × 80 MHz / 8192 = **39.06 kHz**, consistent with
  [Fable's inference](../ideas/fable.md). The wide setting bit was set. The 80–64
  separation is about 625 kHz. This is a baseband measurement on one configuration.
- Step 67 gave the expected signed count of −268 in 107 of 110 snapshots. Three
  exceptions (+244, −369, −722) had higher RMS amplitude. There were no digital rail
  hits in the 1,413,120 ADC samples. The cause of the exceptions is unknown. A crossing
  count alone is a poor estimator when the vector trajectory is disturbed.
- The stock phase helper agreed within 0.001° with host atan2 on the nonzero test
  vectors. The separate FTM delay calibration test returned four observations per call
  (80, 64, 80, 64) under **explicit loopback**. Its per-slot scatter across 12 calls
  per channel ranged from 0.88° to 6.74°. Prefer direct fixed-setting measurements.
  Concatenating those four slots would introduce phase changes with a stationary setup.

## How to reproduce

Follow [the board and RF rules](../AGENTS.md). Build from the repository root with the
pinned SDK sourced. The project uses private C3 PHY dispatch slots and USB Serial/JTAG.
Use a dedicated test board and make a verified full backup before any write.

```sh
out="$PWD/radar/local/astra/build"
idf.py -C radar/astra -B "$out" -DSDKCONFIG="$out/sdkconfig" -DIDF_TARGET=esp32c3 build
python3 -B -m unittest discover radar/astra
```

Provision separately. Check the active partition table against the boot log. A valid
table can be left behind at an unused offset. On this board the first temporary table
replaced an inactive one, so the original application booted. That sector was restored
and verified before using the active redirect. The probe ran from previously blank sectors
and the original application stayed in place. After restoring the active table and the
temporary app area, an independent full 4 MiB read matched the backup byte for byte.

With the probe installed, set `PORT` to the assigned device by ID. Opening it can reset
the chip. These commands require pyserial and create private logs under `radar/local/astra/`.

```sh
python3 -B radar/astra/capture.py "$PORT" survey
python3 -B radar/astra/capture.py "$PORT" drift
python3 -B radar/astra/capture.py "$PORT" repeat
python3 -B radar/astra/report.py "$log"
```

Use each printed filename as `log`. The three command sequences were replayed through the
packaged reader against the original local logs. The bench driver used the same protocol.
The final build adds compile-time checks for chip, SDK, CPU clock and PHY settings.

## Probe details

The device idles in Wi-Fi NULL mode without joining, scanning or sending packets.
The SDK startup power cap is 10 dBm. The probe sets and reads back 8 quarter-dBm units
(2 dBm) at runtime. This setting concerns Wi-Fi traffic. No intentional radiating test
mode is enabled. The firmware uses vendor calibration routines that poll hardware,
so a stalled call may require a reset. Restore the original firmware after the run.

Each line is `astra ` followed by one operation letter and channel 1 or 6, e.g. `astra h1`.
The device buffers measurements inside the calibration and prints them after returning.
The host checks configuration, callback counts and complete replies.

| Operation | Measurement |
|---|---|
| s | Check channel, TX limit and forced gain fields |
| h, r, z | Hold, restart or stop the reference tone |
| w, f, a, g | Vary window, alternate tone 64/80, vary attenuation, alternate gain index |
| p, t | Observe the phase helper or the two-pass FTM calibration before the estimator clears its accumulators |
| k, d | ADC timing at 2,048 and 8,192 samples for tone 128 |
| e, u, v, x, j | ADC snapshots at 8,192 samples for tones 64, 65, 66, 67 and 80 |

[main.c](main/main.c) temporarily instruments the PHY dispatch table. The fixed-tone
experiments run inside [receiver gain calibration](../../targets/esp32c3/baseline/main/rate_helpers/phy_rx_gain_check.c).
The FTM experiment explicitly engages loopback at RX setup and stops the tone before
releasing loopback. It differs from an unmodified FTM run. [adc.h](main/adc.h) reserves
the whole 128 KiB SRAM block, selects the IQ lanes and reports aggregates only.
The initial ADC attempt with default lanes gave inconsistent counts and was discarded.
The [ESP-SDR hardware notes](https://espargos.net/espsdr/) and the firmware project's
`docs/how-it-works.md` explain the SRAM ownership and signal selection.
