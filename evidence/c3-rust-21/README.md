<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust caller trace 21: the complete Rust libnet80211 with entry probes

Runs 18–20 linked the receipt-bound `libnet80211_rust.a` as shipped. Those objects carry no entry
probe, so the runs showed functional parity but no per-body Rust callers. This run links the
same Rust selection with each port's entry probe compiled in (`C3_NET80211_TRACE=ON`,
`tools/net80211.cmake`):

- Each port is built twice from the same source. The untraced build must reproduce the
  receipt's `object_sha256` before the traced build (`build-object.py --trace`) is linked.
- The traced object differs from the graded one only by a call to the probe at entry.
- `link-audit.json` names both hashes for every linked port.

## The two images

| | Retail reference | Rust image |
|---|---|---|
| `C3_NET80211` | `retail` | `rust`, with `C3_NET80211_TRACE=ON` |
| Workload | extra, candidates-01, candidates-02, reach, scan-profile phases | same |
| Coverage table | `C3_COVERAGE=ON` (nothing in the image is instrumented) | same; the Rust probes record into it |
| Wi-Fi cap | 10 dBm | 10 dBm |
| Linked bodies | retail libnet80211 | 525 Rust, 308 C bridge, five named platform overrides |

- Rust image audits: 0 wrong owners, 0 retail libnet80211 sections, 0 panic symbols, 0 placement
  findings.
- The generated sdkconfig and the set of non-net80211 owners are identical to the retail
  reference.

## Why the probe uses the coverage table

The probe records each port's first caller in its `C3_COVERAGE` table, keyed by function
address, so the image contains no list of port names.

A first attempt listed the ports by weak reference instead. It failed in two ways:
- Weakening a name in the probe's translation unit also weakened the probe's own calls. The board
  called address 0 at `esp_wifi_set_storage`. That run is not counted.
- Moved to a separate object, the weak words kept otherwise collected sections alive: 542 Rust
  bodies instead of 525. The image would no longer have matched the shipping link graph.

## The run

One paired open-network run: channel 1, AP fixed at 0 dBm (read back as 0 dBm), retail first.
- Both scenarios passed in 168.1 seconds.
- All 161 `CAND` lines and the scan profiles matched.
- Every host action exited 0 in both scenarios: the block-ack query, the DELBA teardown, and four
  AP-to-board traffic steps (2 × 1,200 and 2 × 900 frames, no send errors).
- The Rust coverage dump was complete: 379 functions, no overflow.

## Attribution (`tools/audit_c3_net80211_reach.py`)

Each port's first on-board return address must be a call site in this ELF. Three forms count:
- a direct call of the port;
- a call of a function that has a linked tail transfer to the port;
- an indirect call (`jalr`), or a call of a dispatcher whose single register tail jump (`jr`)
  entered the port. These are marked `indirect`.

Return addresses in mask ROM, and dispatchers with more than one register tail jump, are not
attributed.

| | Ports |
|---|---:|
| Linked traced ports | 525 |
| Reached from an attributed caller | 367 |
| Of those, previously `candidate` (promoted to `whole` here) | 148 |
| Return address not attributed: ROM dispatcher or ambiguous dispatcher (stay as they were) | 11 |

- 29 attributions are `indirect`.
- 25 are public `esp_wifi_*` APIs called directly by the diagnostic's own workload steps. They are
  marked `application_caller`, and are the same ordinary application calls the C ledger's
  candidates-01 receipts accept.
- Four ports that earlier rounds made `whole` were not reached in this workload. They keep their
  earlier receipts.

`link-audit.json` contains:
- the image hashes;
- linked object names and addresses;
- the graded and traced object hashes;
- caller attribution.

Serial logs, and local machine, interface, network and board identifiers, are not published.
After the run:
- the timer image passed its self-check (`timer_check=pass`);
- the transient AP profile was deleted;
- the AP interface was left down.
