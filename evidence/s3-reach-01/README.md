<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-S3 reach 01: our libphy and libcoexist on a board, with verified callers

These are three paired board phases on one ESP32-S3 SuperMini, against the host's test AP. The board
was capped at 10 dBm and the AP card fixed at 0 dBm, on WPA2 with a throwaway key. Every round ran
the retail image and our image with the same workload (`bench/app-ab/run_ab.py` through
`targets/esp32s3/phy_ab/run.sh`). All 12 runs passed: 6 retail and 6 ours.

**A passing run is not evidence that every reached body is correct.** The images were built when
190 libphy entries were `strong`. Two of them, `pwr_limit_force` and `wait_rfpll_cal_end`, were
reached in every phase (`coverage.json`) and revoked later the same day because their C returned a
wrong value (`docs/esp32s3-result-policy-01.md`). All 12 runs passed with them in the image. Neither
body has a reach receipt today; the 125 receipts are for entries whose graded source is unchanged.

| Phase | Images | Workload | Channels |
|---|---|---|---|
| `reach1` | cov1, built at 3aff7e0f | 2 rounds: 10 s idle; 100 hello, 10 blob (256 KiB) and 20 echo requests; TX power 2/6/10 dBm with read-back; 4 chip resets alternating full and partial RF calibration | 6 |
| `reach2-none` | cov2 `none`, built at 2063b1d2 | as `reach1`, plus a channel change: the AP moves, the board rejoins, and both return | 6 -> 3 -> 6 |
| `reach2-adv` | cov2 `adv`, built at 2063b1d2 | BLE advertising throughout (Wi-Fi/BLE coexistence); load; 2 resets | 6 |

Channel 11 was never used.

## What the images are

- **`ours_radio`** is coex-station relinked by `targets/esp32s3/build_radio.py --phy --phy-set
  strong --coex --coverage`. It holds our C for every libphy entry that was `strong` at the build
  commit (190) and for all 97 libcoexist bodies. The Wi-Fi MAC and BLE stay retail.
- **Coverage images are instrumented builds of the graded source.** Our libphy and libcoexist C is
  compiled with `-finstrument-functions`, and `targets/esp32s3/coverage/s3_coverage.c` records each
  function's first caller.
  - So this is the same C the oracle graded, but not the same object code as the shipping
    (uninstrumented) relink.
  - The receipts' `source_sha256` is the graded source. Both build commits have the same
    `ledger/esp32s3.json`, so each image compiled exactly those bytes.
- **libcoexist is archive-out:** 0 retail libcoexist code sections are linked. 14 of our bodies are
  bound to the mask ROM by the stock ROM script, as in retail, so their ROM copy runs instead.
- **libphy is not archive-out.** The retail `libphy.a` stays linked for the bodies that are not
  `strong` (`linked_from_retail` in `audits.json`). The audit (`build_phy.py`) guarantees two things:
  - no replaced function resolves to retail code;
  - no retail section that holds only replaced functions is linked.

  Retail bytes of a replaced function can remain as dead code inside a shared retail `.iram1`
  section. The audit reports that case without failing it.

## Files, per phase

| File | What it holds |
|---|---|
| `run.json` | The images with their .bin SHA-256; per round, the image, outcome, workload phases, the channels the board connected on, and the TX-power steps with read-back; the radio limits |
| `outcome.json` | Each round's retail and ours outcomes |
| `coverage.json` | Each reached ledger body with its callers: caller function, call site, and the `call8`/`callx8` that ends at the return address |
| `audits.json` | `build_radio.py`'s verdict and counts per image |

Callers in retail code without a symbol (stripped local functions) are named by their link-map input
section. One coverage line per function is kept: the first caller seen.

How a body becomes `whole`: `targets/esp32s3/coverage/s3_reach_receipts.py` writes
`tools/reach-receipts/esp32s3/KEY.json` only for a `strong` entry whose graded source is the one the
image compiled. `tools/s3_reach_check.py` (tier 1) binds each receipt to these files.

Not kept: serial logs, the board's addresses, SSIDs, host names and station dumps. Those stay in the
lane's local evidence.
