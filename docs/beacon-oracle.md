<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Fixed-channel beacon oracle

> **Historical.** The `scan_parse_beacon` trace, guarded insertion, population and passive-path
> pilots described below (`C3_TRACE_SCAN_PARSE_BEACON`, `C3_REPLACE_SCAN_INSERT`,
> `C3_REPLACE_SCAN_POPULATION`, `C3_REPLACE_PASSIVE_PATH`, `verify-passive-path.py`) were removed
> when the complete C replaced them; see [scan-beacon-fixture.md](scan-beacon-fixture.md). The
> `scan_check_hidden` and `check_bss_queue` oracles are unchanged.
>
> The fixtures this page links (`fixtures/...`) are in the unpublished evidence archive, so none
> of its board results can be checked from this repository. The ledger no longer credits the
> AP-record conversion check ("Public AP record conversion") as reach: `wifi_copy_ap_record` has
> no host grade and has been `candidate` (`reach-unclear`) since 2026-12-05. Paths such as
> `baseline/` are relative to `targets/esp32c3/`, and the top-level README no longer describes the
> watchdog reset mentioned under "Reproduce the capture".

[The fixture](fixtures/channel6-transition.log) contains two unedited serial
records for the test AP `C3-Prime-Oracle` on 2.4 GHz channel 6. The AP used
the local address `02:43:33:50:52:01` and had no IP configuration or
forwarding. The ESP32-C3 was revision 0.4 and ran ESP-IDF v6.1.1.

- `BEACON` records the ESP-IDF management-frame callback's bytes, length,
  channel, RSSI, and receive timestamp. The entire 257-byte buffer is saved.
- `STOCK` records the corresponding BSSID from a separate stock passive
  scan. The two samples have independent RSSI measurements.

Replay the first 253 bytes as the 802.11 header and frame body. Information
elements start at offset 36 and end at offset 253. The SDK documents
`sig_len` as including four FCS bytes. In this capture the trailing bytes
are `00000029` and the calculated little-endian CRC-32 is `a94f1e6a`.
Preserve the trailer in the raw capture and exclude it from element parsing.

The SSID element, BSSID in the management header, and channel element match
the stock record. The RSN element advertises PSK, PSK-SHA256, and SAE,
with TKIP and CCMP as pairwise ciphers and TKIP as the group cipher. ESP-IDF
reports `WIFI_AUTH_WPA2_WPA3_PSK` (7), `WIFI_CIPHER_TYPE_TKIP_CCMP` (5),
and `WIFI_CIPHER_TYPE_TKIP` (3), respectively.

## Reproduce the capture

Build with `idf.py build` from `baseline/` after activating ESP-IDF. Use a
test AP on channel 6. Flash the diagnostic application into the existing
factory app partition at offset `0x10000` and use the watchdog reset described
in the [README](../README.md). Capture USB serial through the diagnostic
summary. The diagnostic listens for one second and records the first beacon
from up to 16 distinct BSSIDs, then does a separate one-second passive scan on
the same channel. Keep the two lines for the test AP's BSSID. The full capture
can contain nearby AP identifiers, so keep it in ignored `local/` storage.
The hardware run restored the platform application after collecting the fixture.

## First ABI replacement

`scan_check_hidden` in `libnet80211.a(ieee80211_scan.o)` takes a pointer to
an SSID information element in `a0`. It reads the length at offset 1 and
returns 1 in `a0` for a zero-length or all-zero payload, and 0 otherwise.
The caller supplies the complete element.

From `baseline/`, build with `idf.py -D C3_REPLACE_SCAN_CHECK_HIDDEN=ON build`.
This copies the SDK archive into the build directory, weakens the original
symbol, and gives the unchanged 36-byte routine a second entry name,
`scan_check_hidden_retail`. The C implementation supplies the strong
symbol and increments a diagnostic call counter. Run
`idf.py -D C3_REPLACE_SCAN_CHECK_HIDDEN=OFF build` for a stock diagnostic.

The enabled build's linked disassembly showed four calls into the C
implementation from the stock archive, two from `scan_parse_beacon` and
one each from `scan_add_ssid_do.constprop.0` and `scan_profile_check`.
On the C3, retail and C returned the expected values for 32,897 cases,
including the captured SSID, every length representable by the element,
and every possible first nonzero position at each length. The stock
passive scan made 46 calls into the replacement and returned the expected
BSSID, SSID, channel, and security fields for the controlled AP.

## BSS queue lookup

`check_bss_queue` takes a pointer to six BSSID bytes in `a0` and returns
1 in `a0` for a match or 0 for a miss. In the ESP32-C3 v6.1.1 blob it
takes the global Wi-Fi recursive mutex via the OS adapter, reads the
queue head at `g_ic + 0x130`, and walks entries whose next pointer is at
offset 0 and whose BSSID is at offset 4. It releases the mutex before
returning. These offsets describe the tested blob's private ABI.

Build from `baseline/` with
`idf.py -D C3_REPLACE_CHECK_BSS_QUEUE=ON build`. It can be enabled alongside
`C3_REPLACE_SCAN_CHECK_HIDDEN`. The test compares both routines against the
driver's live queue before and after the blocking scan. Use at least two
visible BSSIDs on channel 6 to exercise the later-entry case. The tests
read the driver queue under its mutex and leave its contents intact.

The linked image redirected all five stock calls to C, including the
instruction-RAM caller in `sta_input`. Both implementations agreed on an
empty queue, first-entry hit, later-entry hit, and populated miss.
After each call the test checked that its task no longer held the mutex.
The stock scan made 40 calls into C, excluding the comparison calls, and
reported the same BSSID, SSID, channel, and security fields as the
controlled fixture. Both replacements were enabled for this run.

## Retail beacon parser trace

Build from `baseline/` with
`idf.py -D C3_TRACE_SCAN_PARSE_BEACON=ON build`. For a retail-only trace,
explicitly set both `C3_REPLACE_*` options to `OFF` if the build directory
has them cached. The trace build redirects `sta_recv_mgmt` through a C
observer that calls the original parser with all three arguments and returns
its result unchanged. Only the first two beacons from `02:43:33:50:52:01`
are recorded. Queue reads use the stock mutex and serial output happens
after the scan. Use the controlled channel-6 AP and retain the `SCAN ABI`,
`SCAN QUEUE`, and matching `STOCK` lines.

The call site and parser in the preserved C3 diagnostic ELF give these
argument fields. Offsets are decimal.

| Register | Evidence used by the trace |
| --- | --- |
| `a0` | RX descriptor. The frame pointer is reached through pointers at offsets 4 and 4. The 16-bit body length is at offset 22. The pointer at offset 16 leads to a signed RSSI byte at offset 0. The pointer at offset 44 leads to a receive channel byte at offset 8. |
| `a1` | Pointer to a 160-byte caller-stack object written by `ieee80211_parse_beacon`. Parsed channel is at offset 4. SSID and RSN element pointers are at offsets 36 and 60. The trace stores offsets into the captured frame. |
| `a2` | Integer flag, observed as 0 in both controlled beacon calls. |
| `a0` on return | Integer result, observed as 0 in both calls. The caller branches on whether it equals -1. |

[The two-call fixture](fixtures/scan-parse-beacon-channel6.log) records the
exact 253 bytes supplied to the retail parser in each call. Both frames
have the SSID element at byte 36 and the RSN element at byte 81. The
length comes from the RX descriptor and independently confirms where the
parser input ends for these captures. The queue lookup uses the transmitter
address at frame offset 10. It equals the BSSID at offset 16 for this AP.

The first call saw an absent entry and left an entry with channel 6,
RSSI -54, auth 7, pairwise cipher 5, and group cipher 3. The second call
received RSSI -44 and left the captured queue fields unchanged, including
the original RSSI. The public stock scan record reported those same
fields. The snapshot covers queue membership and selected fields, so this
fixture can check that state transition without assuming it captures every
write or contains the full driver state needed to invoke retail offline.
The combined build also passed on the board with both helper replacements
enabled.

## First-beacon insertion

Build from `baseline/` with `idf.py -D C3_REPLACE_SCAN_INSERT=ON build`.
This also enables the parser trace. The stock `scan_parse_beacon` still
decides when to call its internal insertion helper. The strong C symbol
at `scan_add_ssid.isra.0` receives the six stock register arguments.

The trace arms C for the first matching parser call when the controlled
AP is absent. For that call, with mesh and OWE-specific fields absent and
no queue limit, C allocates the 96-byte node with the stock Wi-Fi
allocator and calls the retail node-population helper. C then takes the
stock mutex, links the node in descending signed RSSI order, updates the
tail if needed, and increments `scannum`. Ties go after existing entries.
Other calls forward to the original insertion helper, including any
scan that can evict a record.

The [insertion fixture](fixtures/scan-insert-channel6.log) shows one source
insertion into a queue of four existing entries. The count advanced to
five. Both parser calls returned 0, and the controlled AP appeared once
among six stock scan records in descending RSSI order. The selected
fields agreed with the retail trace after accounting for the RSSI of each
run. Linked disassembly showed all five insertion call sites targeting
the C symbol. Both earlier helper replacements were enabled in this run.

## Ordinary passive-scan path in C

Run these builds separately from `baseline/` with ESP-IDF v6.1.1, using the
same controlled AP and starting each scan after Wi-Fi initialization. The
retail command turns off the source switches explicitly so that it works
in a build directory with cached options.

```sh
idf.py -D C3_TRACE_SCAN_PARSE_BEACON=ON -D C3_REPLACE_PASSIVE_PATH=OFF \
  -D C3_REPLACE_SCAN_POPULATION=OFF -D C3_REPLACE_SCAN_INSERT=OFF \
  -D C3_REPLACE_SCAN_CHECK_HIDDEN=OFF -D C3_REPLACE_CHECK_BSS_QUEUE=OFF build
idf.py -D C3_REPLACE_PASSIVE_PATH=ON build
```

The source build takes over from the existing caller of
`scan_parse_beacon` for matching beacons in the diagnostic. The trace
keeps detailed snapshots for the first two.
It covers an unassociated, fixed-channel, wildcard passive scan with the
controlled AP's visible SSID and the observed WPA2/WPA3 transition
security profile. The C path checks the same channel, disarms the
channel timer, checks the queue, and populates and inserts the first
entry. For the repeat it finds the entry and returns without inserting
again. The rate, security, and channel fields are derived from the
parsed elements. The original parser handles other BSSIDs and cases
outside the decision guard. The original population helper handles
profiles outside the source decoder's coverage. Both builds use
Espressif's receive path and public scan-record API.

Compare the [retail capture](fixtures/passive-path-retail.log) and
[source capture](fixtures/passive-path-source.log) from the repo root
with `python3 tools/verify-passive-path.py`. It also accepts paths
to two fresh serial logs in that order. The separate hardware runs
agreed on the queue transition and public record. The 96-byte node
snapshots agreed after masking the queue link, optional allocation
pointers, and independently measured RSSI. Each scan checked that the
repeat left its queue count and normalized node unchanged. Both guarded
parser calls, the first node population, and the insertion reported that
they executed in C. Linked disassembly confirmed the stock caller
reaches the C dispatcher and its source lookup, insertion, and population
callees.

## Paired channel and security checks

Set `-D C3_SCAN_CHANNEL=1`, `6`, or `11` on both builds and preserve
their application images separately. The source path continues to handle
matching repeats after the two detailed snapshots. The diagnostic prints
the counts of later source repeats, retail fallbacks, and unexpected
insertions. The verifier's `--require-full-scan` switch requires a later
source repeat and zero fallbacks or extra insertions.

The capture utility uses an idle NetworkManager Wi-Fi interface to hold
one temporary AP across both flashes. The profile has no IP addresses or
forwarding. It restores the original Wi-Fi settings and the platform
firmware before releasing the board lock. Run from the repository root
with the ESP-IDF Python environment active.

```sh
python tools/capture-passive-pair.py --port "$PORT" --interface "$WIFI_IFACE" \
  --retail "$RETAIL_BIN" --source "$SOURCE_BIN" --restore build/esp32c3_prime.bin \
  --channel 6 --security wpa2-ccmp --output local/pair-6-wpa2
python tools/verify-passive-path.py --channel 6 --security wpa2-ccmp \
  --require-full-scan local/pair-6-wpa2/{retail,source}-serial.log
```

The other test profiles are `open` and `transition`. The verifier
checks the management frame's privacy bit and RSN element against the
profile and compares the normalized private node and public record.

All nine combinations of those three profiles and channels 1, 6, and 11
passed on the C3. The source recorded six to eight additional C repeats per
pair with zero later fallbacks and zero extra insertions. The
[paired recordings](fixtures/passive-matrix/) contain the controlled AP
only.

Pass `--hidden` to both tools to check a hidden profile. The channel-6
WPA2-CCMP pair captured a zero-length SSID element. Retail and C agreed
on the empty public SSID, the zeroed private SSID bytes and length, and
the private hidden flag. The diagnostic includes hidden APs. If the
driver is configured to exclude them, the C path leaves that decision
to retail.

## Continuous scan check

Add `--soak-seconds SECONDS` to the paired capture command to keep the
source image running after its first complete scan. The harness records
one JSON row per diagnostic round in `soak.jsonl`. Each round needs a
successful ABI trace, source repeats, zero later fallbacks or extra
insertions, and exactly one controlled AP record matching the first
source run apart from RSSI. It also records heap measurements and
diagnostic failures separately from scan failures. At the end it writes
`soak-summary.json`, restores the platform app, and checks its USB timer
line.

A pre-soak run found that the old two-block RAM check could fail on
subsequent rounds while the scan and public record still passed. The
diagnostic now tests the same 128 KiB and patterns using four simultaneous
32 KiB allocations. The integrated scan check can run with just one AP.
The standalone queue differential still requires a second distinct
entry to test a later-node hit.

The [overnight run](fixtures/passive-soak-summary.json) followed one
hidden WPA2-CCMP AP on channel 6 for 8 hours and 17 minutes. Of 1,731
rounds, 1,729 passed. Two rounds captured fewer than three target
beacons and returned before the public-record check. There were no
later retail fallbacks, extra insertions, or detected resets. Free
internal heap settled at 268,940 bytes after the first round and stayed
at that value for the rest of the run.

## Public AP record conversion

Add `-D C3_REPLACE_AP_RECORD=ON` to the diagnostic build to route the
stock getter's call to `wifi_copy_ap_record` through C. The caller invokes
it under the Wi-Fi mutex between dequeuing and freeing the node. C gives
the caller its 92-byte public record and invokes the retail conversion
into separate scratch storage to compare every byte against the same
96-byte node.

The [on-board check](fixtures/passive-record-check.log) ran with the
passive path and hidden WPA2-CCMP profile enabled. All six conversions
matched, both implementations preserved the input node, and the three
null-argument cases returned the same status with output untouched.
The linked getter called the C symbol, and the default, standalone
record, and combined builds all compiled.

## Parallel work

Once the input and output contract is stable, the decoder, AP table, and
static analysis of the diagnostic ELF can proceed in separate worktrees
using replay fixtures. These tasks need no board. The radio receive path
needs a physical C3.

One board can serve short hardware checks. Build first, then acquire a
host-wide lock keyed by the board's stable USB serial identity. Hold it
through flash, reset, USB re-enumeration, serial capture, and any restoration.
Record the image identity, board identity, and serial result together. Give
independent hardware tasks separate boards when they need simultaneous or
long-running measurements. Boards sharing a test AP can use one fixed
configuration for passive observations.
