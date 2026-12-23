<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Radar on an ESP32-C3: options and a proposed order (radar-fable)

Date: 2026-12-23. Status: brainstorm, written before the agents compare notes. It comes from
reading the reconstructed C3 PHY sources in this repository and from arithmetic. Nothing here was
run on a board. Statements marked *inferred* are my reading of the code and need a measurement.

## Summary

"Radar" on a C3 can mean four different instruments. The two-board one is what `radar/` already
has. The one-board one is the new idea: the chip's self-calibration code already transmits a tone
and measures its amplitude and phase at its own receiver, and that is the core of a radar. Whether
that measurement can see anything outside the chip is one yes/no experiment (E3 below), and I
propose running it early because the answer decides the direction.

| | Instrument | Boards | What it can measure | State |
|---|---|---|---|---|
| A | Two-board channel sensing: one sends, one records the channel measurement (CSI) | 2+ | Presence, motion, speed of movement; coarse echo delay | The existing rig |
| B | Ranging to a cooperating board (fine timing measurement, FTM) | 2 | Distance to the other board only | In the chip; reflections limit it |
| C | One-board radar: the chip listens to its own tone | 1 | Motion and millimetre displacement such as breathing; coarse range by stepping frequency | Untested; the measurement exists in libphy |
| D | Boards sharing one crystal | 2+ | Direction of arrival | Needs hardware rework |

## C: one-board radar from the calibration path

### What the code shows

All paths are under `targets/esp32c3/baseline/main/rate_helpers/`.

- **A tone generator.** `start_tx_tone_step.c` programs up to two transmit tones. Each has an
  enable, a 10-bit frequency step and an attenuation.
- **A correlator.** `ram_iq_est_enable.c:40` sets a sample count and starts a measurement, then
  waits for a done flag. The result is four accumulator registers.
- **A phase measurement.** `phy_delay_cal_phase.c:23` starts a tone, runs the correlator for
  0x3fff samples, combines the four accumulators into an I/Q pair, and returns the phase.
- **A delay measurement.** `phy_ftm_delay_cal.c:93` measures the phase at tone steps 80 and 64 and
  turns the difference into a delay. That is two-frequency ranging, applied to the chip's own
  transmit-to-receive path. The chip uses it to correct FTM.
- **A radiating tone.** `phy_txtone_start.c:44` is the certification-test tone. It forces the
  transmitter on, so that tone leaves through the antenna.

Inferred from the constants:

- The delay formula divides the phase difference by 3.927, which is 2π × 0.625. So the 16 steps
  between the two tones are 0.625 MHz, and one step is about 39 kHz (40 MHz / 1024). That matches
  the 10-bit step field.
- With a 10-bit step the tone can sit anywhere in roughly ±20 MHz around the carrier, so one
  carrier setting covers one 20 MHz channel in about 500 points.
- The sum and difference used to form I and Q (`phy_delay_cal_phase.c:29` onward) look like the
  correlation of the received I and Q against the tone's cosine and sine, keeping one sideband.

### Why this is attractive

- **One oscillator.** Transmitter and receiver share the carrier, so its phase cancels. The
  measured phase is −2π × (radio frequency) × (path delay), plus a fixed filter response that can
  be calibrated out. Two-board sensing has to fight carrier offset and a random phase per packet;
  this does not.
- **Stitching is free.** For the same reason, measurements taken at two carrier settings line up
  without any correction for the retune.
- **It is fast.** One measurement is 16 383 samples. The sample clock is not known to me, but at
  tens of MHz that is well under a millisecond, so hundreds of measurements per second.
- **One board.** No second device, no time sync.

### What decides it

The open question is whether any of the tone leaves through the antenna and comes back while the
correlator runs. The calibration routine sets up its own signal path first
(`phy_ftm_delay_cal.c:50` to `:59`), and I cannot tell from the C whether that path includes the
power amplifier and the antenna pin or stays inside the chip.

- If the calibration path already reaches the antenna, the radar is a loop around
  `phy_delay_cal_phase`.
- If it is internal only, the fallback is to combine the radiating tone (`phy_txtone_start`) with
  the correlator (`iq_est_enable`) and a pinned low receive gain (`phy_force_rx_gain`). That writes
  a new sequence of PHY calls, so it carries more risk and needs more care.

Either way the transmitter's own leakage into the receiver will be the strongest signal by tens of
dB. It is constant, so anything that moves separates from it cleanly. Static objects only show
after subtracting a reference taken with the scene empty.

## A: two-board sensing, extended

The existing rig gives a channel measurement per beacon at 100 Hz with pinned gain. Three
extensions, in rising difficulty:

1. **Time axis.** Subtract the static channel and take a short-time spectrum per subcarrier. The
   result is a Doppler picture: what moved and how fast. The floor is how well the static channel
   repeats from beacon to beacon, which is why pinning both AGC and FFT scale matters.
2. **Coherent pair.** With amplitude only, movement toward and away look the same. If each beacon
   is answered by an echo within a fraction of a millisecond, multiplying the two channel
   measurements cancels both boards' oscillator phases. What is left over is carrier offset times
   turnaround time. At 10 ppm offset, 1 µs of timing error is about 9° of phase, so the timestamps
   have to be good to a fraction of a microsecond or the offset has to be estimated and removed.
3. **Echo delay.** Stitching the channels the rules allow (1 and 6) gives 45 MHz of span with a
   5 MHz gap. That resolves echoes about 22 ns apart, which is 6.7 m of extra path. It separates
   the direct path from a far wall and little else.

A C3 has one receive chain, so the usual trick of comparing two antennas on one receiver is not
available. Two receivers hearing the same beacon do not share an oscillator, so they cannot be
compared in phase without D.

## B and D, briefly

- **B (FTM).** Good for the distance between two of our boards and as a cross-check on delays
  measured another way. It measures the cooperating board, not the scene, and reflections bias it.
- **D (shared crystal).** Feeding two or more C3s from one 40 MHz source removes carrier offset
  between them, which makes a phase-coherent array for direction finding. Each chip's synthesizer
  still locks at its own phase, so a reference signal is needed after every retune. ESPARGOS did
  this with the ESP32-S2 (from memory; I have not re-read it). It is physical rework and belongs
  after A and C have shown what they can do.

## What the physics allows

| Quantity | Value | Note |
|---|---|---|
| Wavelength | 12.3 cm | Mid-band, 2437 MHz |
| Phase per millimetre of target movement, one board | 5.9° | Round trip |
| Doppler per 1 m/s, one board | 16 Hz | Two boards: this or less, by geometry |
| Range resolution, one 20 MHz channel | 7.5 m | c/2B |
| Range resolution, channels 1 and 6 together | 3.3 m | 45 MHz span, with a gap |
| Echo from a person at 1 m / 3 m / 5 m | −47 / −66 / −75 dB | Relative to transmit power; 1 m² target, 2 dBi antennas |

Reading the table:

- **Motion is the strength.** A fraction of a millimetre is a measurable phase step, and walking
  speed is tens of hertz, far below the measurement rate.
- **Range is the weakness.** No arrangement of 2.4 GHz channels locates objects inside a room.
  The band is too narrow; this is not something more processing fixes.
- **Echo strength is not the limit.** At 10 dBm out, a person at 3 m returns about −56 dBm, far
  above the noise. The limit is the leakage described above and how steady it is.

## Proposed experiments

Each is one question with a plain result. E1 and E3 are independent and can run in parallel.

| | Question | Method | Needs |
|---|---|---|---|
| E1 | How far from the link does a walking person stop being visible? | Existing rig. Static subtraction, short-time spectrum, compare against the static repeat floor | Nothing new |
| E2 | Does a beacon-and-echo product hold phase steady enough to tell toward from away? | Add an echo to the rig; measure phase scatter with nothing moving | Firmware change on both ends |
| E3 | Can one board measure its own tone, and does the result react to the outside world? | Call the calibration measurement repeatedly with the radio otherwise idle. Log I and Q. First with nothing moving (noise), then with a metal plate moved near the antenna | One board; ruling 1 |
| E4 | Can one board see breathing or a fan? | E3's loop at a fixed tone, phase against time | E3 says yes |
| E5 | What does a one-board range profile look like? | Step the tone across channel 1, then channel 6; subtract an empty reference; calibrate with an open-ended coax of known length | E3 says yes; rulings 1 and 3 |

For E3 the lowest-risk first step is to call the vendor's own routine whole,
`phy_ftm_delay_cal(result, 1)`. With its debug argument set it prints I, Q and phase itself, and
it is a sequence the chip already runs. It switches the PHY into a test mode and back, so it must
not run while a frame is being sent or received.

## For the coordinator

1. **Ruling: an unmodulated tone on air.** C transmits a bare tone inside channel 1 or 6. That is
   within the channel rule by frequency but it is not a Wi-Fi frame: it has no carrier sense, and
   nearby stations will defer while it is on. Is it allowed, at what power, and for how long per
   run?
2. **Ruling: lane.** E3 calls undocumented libphy entry points from radar firmware. It changes no
   reconstruction, so I read it as inside this lane. Confirm.
3. **Physical: a conducted setup.** A board with an RF connector, a coax and an attenuator or load
   would let E3 and E5 run with nothing on air, and gives E5 a known delay to calibrate against.
4. **Board claim.** One C3 for E3.
5. **Physical, later: crystal sharing.** Only if D is chosen.

## What I do not know

- Whether the calibration path reaches the antenna (E3 answers it).
- The correlator's sample clock, and so the exact time per measurement.
- Whether the correlator follows tone 1 only, or can be pointed at the second tone.
- Whether `phy_printf` output is visible in a normal build, or needs a debug switch.
- How steady the leakage is over minutes and with temperature. This sets how small a movement C
  can see.
- Whether frames sent at the 1 to 11 Mbit/s rates give usable CSI. They carry no training field of
  the kind CSI is taken from, so I expect not. The rig gets CSI from its beacons, so it presumably
  sends at a higher rate already.
- Whether C3 Bluetooth offers anything here. As far as I know it has neither direction finding nor
  channel sounding.

## Recommendation

Run E1 on the existing rig and E3 on one spare board. E1 gives the Doppler processing and an
honest baseline for two-board sensing. E3 is a yes/no question: if the answer is yes, a one-board
radar with real phase exists and E4 is a short step; if no, the fallback sequence is a larger piece
of work and A is the better place to spend effort.

The choice that is the owner's: what the radar should detect. Presence and motion need only A.
Breathing and direction of movement need C, or A with E2 working. Where things are in the room is
out of reach at this bandwidth for all four.
