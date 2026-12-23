<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Can one stock ESP32-C3 see its own echo?

Research proposal from radar-astra, 2026-12-23. No hardware measurements yet.

**Test whether the C3's calibration circuit can measure a reflection at the antenna.**
The calibration code requests a tone and reads its in-phase and quadrature (IQ) components.
If the measurement includes an external return and keeps a stable phase reference, one board
could sense displacement and radial velocity. A purely internal loopback could produce a
stable signal even with no sensitivity to the outside world.

Keep the existing two-link, 100 Hz ESP-NOW channel state information (CSI) rig as the motion
baseline. The single-board test asks a different question. Can we recover **how far a metal
plate moved and in which direction** from the phase of its reflection?

## What the reconstructed radio code tells us

- [Fine timing measurement calibration][ftm] enables both clock paths, adjusts gain or
  attenuation, and compares phases at tone settings 80 and 64. Those are control values.
  Enabling clocks alone tells us neither the radiated frequency nor the antenna switch state.
- [The phase measurement][phase] starts a tone, waits 2 µs, runs the IQ estimator and
  combines four front-end register values into signed `sig_i` and `sig_q`. Its debug output
  already includes both. Preserve this pair before computing an angle. The [phase helper][angle]
  returns zero whenever either coordinate is zero.
- [The PHY dispatch table][patch] selects [a windowed IQ estimator][estimator]. It calls
  [a gain trigger][trigger] that can write the gain and clear its force bit. The estimator
  also polls for completion without a timeout. Check gain across each capture and plan
  independent shutdown if a capture stalls.

In the [C3 ledger][ledger], `phy_ftm_delay_cal` and `phy_delay_cal_phase` are both
`strong` and `candidate`. The oracle matched the vendor code on its test cases. Board runs
reached [the tone generator][tone-reach] and [the estimator][est-reach] individually. The complete
measurement path, its phase stability and any sensitivity to an external echo remain unverified.

## What would count as an echo?

For a single moving reflector and static leakage, the ideal complex reading is

```text
z(t) = I(t) + j Q(t) = L + A exp(j [φ₀ ± 4π x(t) / λ]) + noise
```

Here `L` includes direct leakage and stationary reflections, `x` is radial displacement
and `λ` is the wavelength of the measured RF tone. The sign depends on the IQ convention.
The path to the plate and back changes by twice the displacement. Under this
[continuous-wave model][cw], a round trip in the IQ plane takes **λ/2 of plate travel**.

At a nominal 2.4 GHz, λ is about 12.5 cm. A 1 mm movement rotates the echo by 5.76°,
5 mm by 28.8°, and 1 cm by 57.6°. A 3.125 cm step reverses the echo vector and 6.25 cm
returns it to its starting angle. At 1 m/s the Doppler frequency is about 16 Hz.
These are predictions for the echo component. They say nothing about the smallest
movement the hardware can detect.

A large `L` can leave the angle of the total signal nearly constant. Plot I against Q.
Fit the circle centre on a calibration traverse spanning several turns, then hold that
centre fixed for a second traverse. Unwrap the angle of `z − L` only where its magnitude
clears the noise floor. Recover relative displacement as `λ Δφ / (4π)` up to sign.
One tone leaves the starting range ambiguous.

## A first bench test

This is a proposal for coordinator review. Follow `radar/AGENTS.md` for board allocation,
flash backup and restoration, and all RF work. Use only our devices on channel 1 or 6.
Set and read back the C3 transmit limit of at most 10 dBm in firmware. A Wi-Fi power
setting alone does not establish the output of a calibration tone. Keep the tone experiment
on paper until the coordinator confirms a shielded setup and a way to verify the actual
test path meets the frequency and power limits. Keep all traces and logs in `radar/local/`.

1. **Check the outgoing path.** In the shielded setup, compare tone off and on with
   an independent spectrum instrument or a second C3 able to observe the tone. Check its
   frequency and whether it follows the setting. A witness can detect leakage even when
   the antenna is disconnected internally. It cannot establish a return path.
2. **Measure drift.** Hold the board, cables and target still. Try one uninterrupted tone
   and repeat just the estimator window. Aim for 500 timestamped IQ pairs per second and
   measure the actual cadence, gaps and clipping. Compare against restarting the tone per
   window. Hold attenuation fixed, pin both [receiver gain][agc] and [FFT scale][fft] and
   verify the settings survive capture. Reject runs with unexplained gain or phase resets.
3. **Move a plate.** Translate a metal plate radially over about 25 cm in measured steps
   of 5 mm, pause at each mark and reverse. Then try smooth passes at two speeds and a
   different starting distance. Leave the radio and its USB cable fixed. Repeat the carriage travel
   with the plate removed and take a stationary control of equal duration.
4. **Predict the return traverse.** Use the observed carrier to predict the spatial period
   before inspecting the repeat. At nominal 2.4 GHz expect about four turns over 25 cm.
   Phase versus position should have the same slope on both passes, with magnitude 4π/λ.
   Phase versus time should reverse slope when the plate turns around. Compare the mismatch
   at each mark with stationary scatter. Doubling the speed should double the temporal
   frequency while preserving the spatial period.

Proceed to Doppler tracking if the winding repeats with position, reverses with motion
and disappears in the controls. If only very close objects perturb the reading, test
antenna loading as a proximity or reflectometry effect. If the witness sees a tone but
the IQ pair stays fixed, check saturation and internal coupling before investing in
ranging. If the witness sees nothing, check its sensitivity with a known source first.

## How the other ideas compare

| Approach | Hardware | First useful result | Main uncertainty |
|---|---|---|---|
| Router CSI | One C3 and our AP | Motion score from changes in subcarrier magnitudes | Packet cadence and rate changes |
| Bistatic CSI | Our beacon and one or more C3 receivers | Compare the same movement across the existing links | Independent clocks and link geometry |
| Continuous-wave calibration | One C3, plus a witness for validation | Signed radial displacement of one plate | Can an echo reach the estimator? |
| Bistatic raw IQ | Separate transmitter and receiver | Recover a repeatable reference from the direct path | Burst gaps and oscillator drift |
| Stepped frequency | One coherent path or a separate reference | Distinguish delays in a synthetic test | Unknown phase offsets after retuning |
| Coherent array | One beacon and multiple calibrated receivers | Recover a known change of bearing | Relative phase and timing across receivers |

**CSI baseline.** [Espressif's CSI examples][esp-csi] cover router and peer illumination.
Our [existing callback][csi] counts packets from our AP and has a [board trace][csi-reach]
for CSI processing. For comparison, use only our beacons, retain only counts or CSI, and
compare a short-window subcarrier magnitude variance against a stationary baseline. Verify
both gains per frame in receive control word 5 (AGC bits 24–31 and signed FFT scale bits
16–23). Report missed packets, false triggers at rest and detections per traverse. A
bistatic reflection follows the sum of the two path lengths, so the single-board λ/2
prediction generally changes with geometry.

**Raw IQ and arrays.** [ESP-SDR][sdr] reports burst reception on the C3. Its authors
started with [`adctrig`][adc]. The firmware README's supported chips table and snapshot
limits give a useful scale. At 16 MS/s, 16,380 samples span about 1 ms. One such burst
cannot resolve a 16 Hz shift by ordinary spectral analysis. Test whether a
direct-path reference can cancel clock drift across bursts before attempting Doppler.
For an array, first measure the relative phase drift with one stationary source.
Simultaneous packet numbers alone cannot establish phase coherence.

**Range profiles.** Start in simulation. Subtract a static complex background at each
frequency, then take an inverse Fourier transform across uniformly spaced tones.
For a coherent monostatic sweep, [range resolution][range] is roughly `c / (2B)`.
Hypothetical bandwidths of 20, 40 and 80 MHz give about 7.5, 3.75 and 1.875 m respectively.
These figures are independent of the millimetre-scale phase examples above. Two allowed
Wi-Fi channels do not provide a filled sweep. A first check for any future frequency
experiment is whether revisiting the same tone on a static path recovers the same phase.

[ftm]: ../../targets/esp32c3/baseline/main/rate_helpers/phy_ftm_delay_cal.c#L50-L100
[phase]: ../../targets/esp32c3/baseline/main/rate_helpers/phy_delay_cal_phase.c#L23-L49
[angle]: ../../targets/esp32c3/baseline/main/rate_helpers/phy_get_sig_phase.c#L13-L22
[patch]: ../../targets/esp32c3/baseline/main/rate_helpers/phy_get_romfunc_addr.c#L125
[estimator]: ../../targets/esp32c3/baseline/main/rate_helpers/ram_iq_est_enable.c#L35-L58
[trigger]: ../../targets/esp32c3/baseline/main/rate_helpers/phy_force_rx_gain_trig.c#L21-L38
[ledger]: ../../ledger/esp32c3.json
[tone-reach]: ../../tools/reach-receipts/start_tx_tone_step.json
[est-reach]: ../../tools/reach-receipts/ram_iq_est_enable.json
[agc]: ../../targets/esp32c3/baseline/main/rate_helpers/phy_force_rx_gain.c
[fft]: ../../targets/esp32c3/baseline/main/rate_helpers/phy_fft_scale_force.c
[csi]: ../../bench/app-ab/apps/pp-features/main/pp_features.c#L67-L71
[csi-reach]: ../../tools/reach-receipts/wdev_csi_rx_process.json
[adc]: ../../targets/esp32c3/baseline/main/rate_helpers/adctrig.c
[cw]: https://pmc.ncbi.nlm.nih.gov/articles/PMC8512675/
[esp-csi]: https://github.com/espressif/esp-csi
[sdr]: https://espargos.net/espsdr/
[range]: https://www.ti.com/lit/wp/spyy005a/spyy005a.pdf#page=5
