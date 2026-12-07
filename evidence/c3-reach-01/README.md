<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 01: libpp, libphy, libcoexist and libcore coverage on the cumulative Wi-Fi diagnostic

Two paired board rounds on one C3 SuperMini against a host test AP on channel 1. The board was
capped at 10 dBm (`CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10`) and the AP card was fixed at 0 dBm and
read back as 0.0 dBm. Each round flashed the retail image and then the source image, and ran the
same workload on both. Both scenarios passed in both rounds.

| Round | Security | Workload phases | Seconds | Candidates reached |
|---|---|---|---:|---:|
| `open-20261206T185723` | open | extra, candidates-01, candidates-02 | 94.9 | 339 |
| `wpa2-softap-20261206T190351` | WPA2-CCMP, plus board SoftAP with a host client | the same | 112.0 | 342 |

## Images and audits

The source image is the archive-out build (`tools/check-wifi-workloads.sh`): `libpp`, `libphy`,
`libcoexist`, `libcore`, `libnet80211` and the BT archives are left out of the link entirely.
`audits.json` records, per round, the flashed image hashes and the audit verdicts:
- ownership: 1,596 linked ledger bodies in the open round and 1,600 in the WPA2/SoftAP round, 0
  retail-owned, 0 of unknown owner;
- removed sections: 0 bytes of retail Wi-Fi, PHY or coexistence code; every archive marked out is absent;
- graded-built, shadow and data audits: 0 findings.

The flashed `.bin` hashes in `run.json` equal the audited builds'.

## Instrumentation

The source image was built with `C3_COVERAGE=ON` over `libpp.a`, `libphy.a`, `libcoexist.a` and
`libcore.a`. Two kinds of body were left uninstrumented; reach for them needs the trace method:
- **naked bodies** (63 in these archives; `tools/coverage_sources.py`). The hook call has no
  frame to run in. The first build hung the wifi task in `pm_disconnected_wake`.
- **pass-through bodies** (341 in the build used; `tools/coverage_unsafe.py`). That figure does not
  reproduce from the committed tool, which flags 334 bodies in these four archives today (305 of
  them not also naked). Retail reads or forwards more
  argument registers than the C definition declares, or the callee's arity is unknown. The hook
  call clobbers those registers. The second build faulted because `phy_dig_reg_backup(void)` tail-calls
  ROM with the caller's a1 still in place.

Instrumentation can perturb timing. With these exclusions, the instrumented source image got the
same pass verdict as retail in both rounds. This fixture has no uninstrumented source round to
compare against (parity rounds start with c3-reach-04), and its published record is the pass
verdict per round, not a line-by-line comparison.

## Files

Each round directory holds the reduced, privacy-clean output of `tools/reach_reduce.py`:
- `run.json`: image hashes, channel, security, AP power and workload flags;
- `outcome.json`: the paired outcomes;
- `coverage.json`: the source ELF hash, the probe totals, and every reached ledger body with its
  first caller.

`tools/reach_receipts.py collect` reads these files, and `promote` turns them into receipts.
Serial logs, ports, interface, network and board identifiers are not published. The board's 10 dBm
cap is stated here only: `run.json` records the AP card's power, not the board's.

## Caller audit note

The final leaf-campaign caller audit of both rounds stopped on two observations retained from
`evidence/c3-rust-03` (`cipher_map_net80211_to_public_cipher`, `wifi_ant_to_ant_type`). Those
are libnet80211 bodies that the Rust image reached, and this C image did not. That doesn't affect
these receipts, which come from coverage records, not from that audit.

## Correction (2026-12-06): no AP-to-board traffic in this run

`tools/rig_traffic.py`, the host side of the candidates-02 `traffic`, `agg` and `delba` steps, was
missing from this tree until commit 4519ee57. In both rounds, and in both images of each, the two
`traffic` steps and the `agg` and `delba` steps exited with an error that the capture tool did not
then report (the four hostapd steps were skipped by design on the default AP). So no AP-to-board data was sent: the A-MPDU
downlink, the AP's block-ack session towards the board, and the DELBA teardown did not happen.
The board's own uplink, its TX block-ack session and the action-frame steps did run. The reach
records are unaffected, because they list only bodies observed reached. Since 4519ee57 the helper is
back, and a failed host step now makes the scenario inconclusive.
