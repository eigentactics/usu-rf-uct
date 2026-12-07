<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 03: BLE controller coverage, GATT workload against a C3 central peer

This fixture holds four paired BLE rounds on a C3 SuperMini. Each round ran the BLE GATT workload
(`targets/esp32c3/baseline/main/ble_diagnostic.c`): advertise, accept a connection, serve the token
read and the echo write and read, then disconnect. The peer was a second C3 running
`targets/esp32c3/ble-peer`, a stock ESP-IDF NimBLE central. The bench host's own adapter could hear
almost no advertisers, so it was not used.

The peer never scans. It connects directly to the address the board prints, and only if that
address is on the allowlist of the bench's own boards. It reads and checks the token, writes 16
random bytes, reads them back and verifies them. Both boards ran at 0 dBm
(`CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_N0`, which `tools/check-ble-workload.sh` checks in every build).

In every round the retail image ran first, then the reconstructed one, with the same workload.
Both passed in all four rounds.

| Round | Instrumented | Functions recorded | BT candidates reached |
|---|---|---:|---:|
| `ble-gatt-shard1-20261206T202010` | libbtdm_app shard 1 of 4, libphy, libcoexist | 118 | 9 |
| `ble-gatt-shard2-20261206T202331` | shard 2 of 4, the same | 122 | 13 |
| `ble-gatt-shard3-20261206T202638` | shard 3 of 4, the same | 134 | 20 |
| `ble-gatt-shard4-20261206T202945` | shard 4 of 4, the same | 129 | 16 |

The controller has too many bodies to instrument in one image, so it was split into shards of its
sorted sources (`tools/coverage_sources.py` `ARCHIVE@K/N`). Naked bodies and pass-through bodies
(`tools/coverage_unsafe.py`) stayed uninstrumented, as in c3-reach-01.

The BLE run ends about 2 s after boot, before the coverage task's first dump. So
`tools/ble-board-pair.py --linger` kept reading after the completion line until a `COVER done` line.

## Images and audits

The images were built by `tools/check-ble-workload.sh` from branch `claude/c3-reach` at e86dc422
(in main's history), in the `removed` variant. That variant leaves `libbtdm_app`, `libbtbb`,
`libphy`, `libcoexist`, `libpp`, `libcore`, `libnet80211` and the other radio archives out of the
link. `audits.json` records each shard's verdicts from its build log:
- 716 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail radio code;
- graded-built, data-verify, bt-regions and placement audits pass.

Each round's flashed image hash in `run.json` was checked against the shard's saved build when
the round ran; `audits.json` holds no build hash, so that comparison cannot be repeated from the
published files.

## Result

58 libbtdm_app candidates got a first caller. libphy and libcoexist bodies were reached too, but
every one of them was already whole. The plain GATT exchange covers little of the controller.
Connection-parameter, PHY and data-length updates, pairing and sustained notifications are the
next BLE workloads.

Each round directory holds `tools/reach_reduce.py --ble` output: `run.json`, `outcome.json` and
`coverage.json`. Ports, addresses and serial logs are not published.

**Later result (ledger at main `063c2982`, 2026-12-06, while the reproduction sweep was still
running).** One of the 58 bodies, `r_llc_llcp_tx_check_hack`, was `unreproduced`: its recorded
grade does not reproduce on today's oracle (`evidence/c3-reproduce-01/`). The ledger has the
current labels. Reach is unaffected.
