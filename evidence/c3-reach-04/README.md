<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 04: ESP-NOW against a peer board

These are two paired rounds on a C3 SuperMini, against the host test AP on channel 1. The board
was capped at 10 dBm and the AP card at 0 dBm. A second C3 ran `targets/esp32c3/wifi-peer` as the
ESP-NOW peer: stock ESP-IDF on channel 1 at 10 dBm, with locally administered MACs, answering only
the board under test.

The workload was the extra, candidates-01 and candidates-03 phases. The ESP-NOW part went like
this:
- the board ran ESP-NOW init, send callbacks, peer add, count, send, delete and deinit;
- it exchanged messages with the peer: first plain, then with a primary master key and a peer's
  local master key, so the board sent and decrypted encrypted ESP-NOW action frames.

In each round the retail image ran first, then the archive-out source image, with the same
workload. Both passed in both rounds (60 s each). All 82 `CAND` lines matched retail line by line,
including every ESP-NOW step.

| Round | Caller audit | Candidates reached |
|---|---|---:|
| `espnow-20261206T223903` | stopped (below) | 28 |
| `espnow-20261206T224154` | passed | 28 |

The first round's leaf-campaign caller audit stopped on an unattributable return address for the
traced libnet80211 body `esp_wifi_sta_pmf_enabled`. The address resolved to `mt_set_lmk_impl`, the
reconstructed libespnow helper that sets the local master key. That is a real caller the audit did
not yet know about. `tools/check-wifi-workloads.sh` now trusts it in peer runs, and the second round,
on the same image, passed the audit.

## Instrumentation: an exception for libespnow

The source image instruments `libespnow.a` with `C3_COVERAGE`. Only its one naked body is left out.

`tools/coverage_unsafe.py` would exclude 44 of the 51 bodies. Most are API wrappers whose retail code
leaves argument registers live across indirect calls into the OS-abstraction table, and that rule
cannot rule out pass-through for those. They were instrumented anyway. The acceptance condition was
that the instrumented image behaves exactly like retail across every compared step, including all
the ESP-NOW ones. It did, in both rounds. A reach record claims only that a real caller entered the
body.

### Conditions added afterwards (coordinator ruling, 2026-12-06)

- `instrumented-despite-flag.json` lists the 25 reached libespnow bodies that `coverage_unsafe.py`
  had flagged, with the rounds that reached them.
- `parity-uninstrumented.json` records one more paired round of the same workload, on the
  archive-out source image built *without* `C3_COVERAGE` from main f7d19b0e. Retail and source
  both passed, and all 82 `CAND` lines matched (23 of them ESP-NOW steps). The audits were clean:
  1,600 linked bodies, 0 retail-owned, 0 bytes of retail Wi-Fi code, `libespnow.a` out.

So on this workload's 82 compared lines the reconstructed libespnow matched retail with and
without instrumentation. That is one 60 s workload, which 24 of the 51 libespnow bodies did not
enter. An instrumented divergence would void the flagged bodies.

The published files record the 82-line match for the uninstrumented round only
(`parity-uninstrumented.json`). The match in the two instrumented rounds, the count of 23 ESP-NOW
steps and the board's 10 dBm cap are from the unpublished serial log and build records.

## Images and audits

Both rounds flashed the same images. The source image was built by
`tools/check-wifi-workloads.sh` from branch `claude/c3-reach` at 32b229bc. `audits.json` records:
- 1,600 linked ledger bodies, with 0 retail-owned and 0 of unknown owner;
- 0 bytes of retail Wi-Fi code;
- every archive marked out is absent, `libespnow.a` included;
- graded-built, shadow and data audits: 0 findings.

## Result

27 libespnow candidates got a first caller. The 28th reached body is in libpp, but its name is
shared with another ledger body, so `collect()` does not credit it. 24 libespnow bodies were still unreached after this fixture (c3-reach-07 later covered 22 of them). The exchange never calls the
API getters and setters they serve: peer fetch and get, user OUI, version, peer rate
configuration, wake window, channel switch, remain-on-channel, and unregistering the send
callback. An API sweep would cover most of them.

Files follow the earlier fixtures (`tools/reach_reduce.py`).
