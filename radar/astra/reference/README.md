<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent power check on two ESP32-C3 boards

**Stopped at calibration on 2026-12-23.** A fixed receiver could identify the source's
normal Wi-Fi frames. It could not establish that the [loopback tone](../README.md)
was present and no stronger than those frames. We made one comparison, left the PA
test modes unused and stopped. There is no reflector result or displacement estimate.

## What the receiver saw

The final comparison used channel 1. Both C3s set and read back the Wi-Fi maximum of
40 quarter-dBm units (10 dBm). The reference was an acknowledged unicast ESP-NOW
frame from the same board, received at −87 dBm. Its median integrated power was 6.23 dB
above the preceding background. We compared **total received energy** in equal-length
integrations at the same gain. The RSSI field only describes the decoded packet.

| Window | Valid integrations | Median power relative to the frame |
|---|---:|---:|
| Reference frame | 35 | 0 dB |
| Before the scheduled tone | 119 | −6.50 dB |
| First 1 ms of the comparison | 60 | +3.12 dB |
| Middle 1 ms | 60 | +2.98 dB |
| Last 1 ms | 59 | −6.88 dB |
| After the scheduled tone | 119 | −6.95 dB |

These ratios use 10 log₁₀ of the ratio of median accumulator readings, including
background. The receiver made 776 valid integrations in the timed capture, with zero
reported errors. The table uses interior windows to leave margins at both transitions.
The first two elevated readings cannot be assigned to the tone. The last returned
to background. Elevated energy also occurred in controls without a tone. The detector
has no frequency selectivity within its passband that would identify this source.

The source saw the expected step 128, attenuation 64 control word. It held the
first loopback setting for 4.400 ms. The **entire** calibration call, including a brief
second library tone, took 5.159 ms. The tone-enable bit was clear afterward. The
source attempted its local IQ window 2.500 ms into the hold and rejected it. Its zero
output fields are placeholders. The firmware combined gain and timing checks into one
flag, so the cause is unresolved. The [earlier gain reset](../README.md#timing-gain-and-tone-spacing)
is a possibility. The fixed receiver's checks were separate.

## How the comparison worked

- We used two fixed boards. Identifiers are in a private build header. The receiver
  checked the sender, destination, reference payload, channel and receive status.
  No promiscuous mode, raw frame injection, traffic recordings or other peers were used.
- During link setup a normal packet with automatic gain suggested AGC 79 and FFT scale 0.
  No power comparison was made during training. Both settings were pinned for the
  reference and timed receiver windows. The receive metadata agreed. Channel 6 had a
  weak reference. Channel 1 gave three successive acknowledgments before timing tests.
- The [firmware](main/main.c) reads the front-end power accumulator with window code
  1023, using the [C3 register sequence](../../../targets/esp32c3/baseline/main/rate_helpers/ram_iq_est_enable.c)
  with a timeout and without the library gain trigger. It keeps a short rolling buffer
  of power counts in RAM. Only the source reads IQ, inside calibration.
- The witness used its receive callback as a clock origin. The source used its send
  completion callback. A second normal frame after 60 ms checked the timing. Its
  timestamp was 647 µs after the expected mark in the accepted dry run, including
  channel access time. This checks timing approximately. It does not synchronize RF phase.
- A fresh acknowledged frame preceded the one loopback comparison. The source entered
  the hold 60.415 ms after its callback. The witness measured the three consecutive
  milliseconds from +1 to +4 ms relative to its 60 ms mark. The two off windows were
  −3 to −1 ms and +6 to +8 ms. The earlier internal experiment's gain and FFT settings
  are independent of this witness.
- The [host checks](gate.py) required both marker frames, correct timing and settings,
  and a packet median at least twice the preceding background. During comparison all
  three interior medians had to exceed both off medians by at least a factor of two,
  and even the largest had to be no greater than the frame median minus its background.
  This conservative screen would still need signal attribution. The local check failed
  first. The witness data independently failed both power conditions.

The Wi-Fi cap does not calibrate a private PHY tone. The result leaves both radiated
power and the external return path unknown. A follow-up would need an independently
calibrated, frequency-selective measurement in a shielded or conducted setup and a
separate check of local estimator validity. The moved, fixed and removed reflector
controls remain pending.

## Airtime and restoration

Over approximately 447 s the source requested 30 normal frames on channels 1 and 6.
There were 16 successful send callbacks, 13 failures and one callback timeout.
The witness reported 22 matched receptions. A missing acknowledgment can coexist
with a successful reception. The host retained command times and outcomes privately.

| Activity | Airtime accounting |
|---|---|
| 26 requests at 1 Mb/s | 91 bytes with long preamble, 0.920 ms each, 23.92 ms nominal |
| 3 requests at 6 Mb/s with retry limit one | 219 bytes assumed, about 0.322 ms each, 0.966 ms nominal |
| First 6 Mb/s request | Timed out after 30 ms with driver defaults. Retry count unknown |
| One loopback call | Count the full 5.159 ms conservatively, including setup and teardown |

For the first request, 32 attempts at 0.322 ms would add 10.304 ms in separate
frames using the [default limit](../../../targets/esp32c3/baseline/main/rate_helpers/lmacInit.c).
All subsequent sends set both retry limits to one. Allowing 0.304 ms per possible
ACK for 61 frame attempts gives an estimated **58.9 ms** including the whole loopback
call under those assumptions, about 0.013% of the session. This is a budget estimate.
The first request's retry timing and exact total airtime were not measured. Send
callback latency includes contention and waiting. The later frame pairs were spaced
by at least 60 ms, host commands by at least 250 ms. No cert-test TX was used.

The receiver's as-found dump matched its factory backup before writing. Its temporary
application occupied unused sectors. We restored the original partition table and
the entire touched extent. A fresh 4 MiB read matched both copies of the original
byte for byte. The source was left idle with this application installed by agreement.
No power check runs automatically on boot.

## Offline review and build

The [board rules](../../AGENTS.md) apply. This is a record of a **failed power check**.
The build commands below do not flash a board. The source must recognize one of the two
private station addresses to start Wi-Fi. In an ignored directory under
`radar/local/`, supply `pair.h` defining two distinct `static const uint8_t` arrays
named `source[6]` and `witness[6]` for the assigned pair. Keep the binary private too.

Run these commands from the repository root with ESP-IDF v6.1.1 sourced.

```sh
pair="$PWD/radar/local/astra/ref"
out="$pair/build"
idf.py -C radar/astra/reference -B "$out" -DSDKCONFIG="$out/sdkconfig" \
  -DSDKCONFIG_DEFAULTS="$PWD/radar/astra/sdkconfig.defaults" \
  -DPAIR_DIR="$pair" -DIDF_TARGET=esp32c3 build
python3 -B -m unittest discover -s radar/astra/reference
```

For offline review, give `gate.py` two private files containing the respective
`REF` lines for one command through `REF done`, source first and witness second.
Use `--dry` for the two-frame check. The script never opens a serial port.
The delivered build adds a check for the private header. The standalone review
command wraps the same checks used on the bench.
