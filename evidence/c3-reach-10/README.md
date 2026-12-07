<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 reach 10: ROM-bound BLE controller bodies, in the ROM-override build

810 `libbtdm_app` bodies are ROM-bound (`runs_from: rom`). 331 already had reach receipts from
earlier override runs; this fixture addresses the 479 that were still candidates. A normal link
resolves ROM-bound bodies to the chip's mask-ROM copies, so their C runs only in the opt-in
ROM-override build. That build is
`tools/check-ble-workload.sh` variant `removed-romov`, with `C3_ROM_OVERRIDE=ON` and
`C3_ROM_OVERRIDE_BT=ON`. This fixture shows real callers reaching that C on a board.

## Rounds

There are eight paired BLE rounds on a C3 SuperMini with the rich workload of
`targets/esp32c3/ble-peer`:
- **Peer:** a second C3 as the NimBLE central. It never scans, connects only to allow-listed bench
  boards, and runs at 0 dBm, like the board.
- **Workload:** MTU 247, data-length extension, 2M PHY, connection intervals of 30, 7.5, 100 and 30 ms,
  just-works pairing with encryption, 100 echo rounds of 64 bytes, then the coded PHY with 26
  more rounds, and back to 1M.

In every round the retail image ran first, then the `removed-romov` image, with the same workload.
Both passed, and the central's 12-step lists were identical.

Each round instrumented one shard of the override sources with `C3_COVERAGE`
(`tools/coverage_sources.py rom-override-bt@K/8`, about 96 sources each, naked shims left out).
Instrumenting all of them at once leaves NimBLE too little heap. `tools/ble-board-pair.py --linger`
read on after the completion line until the coverage dump.

| Round | Functions recorded | New candidates |
|---|---:|---:|
| `romov-shard1` (validation) | 43 | 5 |
| `romov-shard2` | 60 | 2 |
| `romov-shard3` | 67 | 7 |
| `romov-shard4` | 66 | 11 |
| `romov-shard5` | 88 | 6 |
| `romov-shard6` | 85 | 8 |
| `romov-shard7` | 60 | 8 |
| `romov-shard8` | 59 | 8 |

## Discipline

- **Validation first.** Shard 1 ran alone before the other seven.
- **Negative control.** `r_lld_sync_frm_rx_isr`, the periodic-advertising-sync receive handler,
  was instrumented in shard 1. This workload never uses it, and it was not reached.
- **Parity.** One more round of the same workload ran on the *uninstrumented* `removed-romov`
  image. Retail and source passed with identical 12-step lists (`audits-and-parity.json`).
- **Flagged bodies.** 53 of the 55 reached bodies are pass-through bodies flagged by
  `tools/coverage_unsafe.py`. Most BT bodies forward arguments into ROM. They are listed in
  `instrumented-despite-flag.json` and count under the coordinator's ruling of 2026-12-06: the
  instrumented and the uninstrumented images both passed this workload like retail. The published
  record of that is identical 12-step lists in the one uninstrumented parity round; the identical
  lists in the eight instrumented rounds are from the unpublished serial logs.

## Images and audits

The images were built from branch `claude/c3-reach` at 3b09506c and its successors. Per-shard build
audits (`audits-and-parity.json`):
- 1,512 linked ledger bodies, 0 retail-owned, 0 of unknown owner;
- 0 bytes of retail radio code;
- graded-built, data-verify and bt-regions audits pass.

Each round's flashed image hash was checked against the shard's saved build when the round ran;
`audits-and-parity.json` holds no build hash, so that comparison cannot be repeated from the
published files.

## Result

55 ROM-bound libbtdm_app candidates got a first caller, among them HCI packet handling and
command-complete events, advertising-handle lookup, and connection-parameter updates. They become
whole and keep `runs_from: rom`: the reach shown is of the C in the ROM-override build, which a
normal link does not use. The other ROM-bound bodies serve features this workload does not
exercise.

**Later results (ledger at main `063c2982`, 2026-12-06, while the reproduction sweep was still running).** Of the 55
bodies this fixture made whole, 5 were `unreproduced`
and one, `r_hci_cmd_received`, was `revoked`: today's oracle shows its C diverging from retail
(`evidence/c3-strength-audit-01/` and `evidence/c3-reproduce-01/`; the ledger has the current
labels). The ROM-override build no longer selects revoked bodies, so that body now runs from mask
ROM in every image; its `whole` label rests on this fixture's rounds, which ran before the
revocation with the divergent C in the image and passed.
