<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 grade reproducibility 01

Most C3 grading receipts were historical: the grade predated committed receipts. This sweep
re-grades every C3 entry outside libnet80211 (which belongs to the Rust lane) on today's RV32
oracle. It runs on the tree at 449e6814, after regenerating each entry's searched case pools from
the pinned SDK with `oracle/regenerate-cases.py`'s commands, and goes through `tools/regress.py`
with `--receipts`.

The order is `whole` entries first, then strong candidates, then the rest, one archive at a time.
`tools/grade_reproduce.py` reduces each batch:

- **Reproduced.** The receipt becomes raw-derived (`historical: false`) and records today's case
  count, branch coverage and strength.
  - `oracle_files_sha256` covers every file the grade read. Tracked files match commit 449e6814.
  - `fixture.digest` covers the regenerated pool files, which are not in git, so anyone who
    regenerates them can compare.
  - The ledger changes only downward: `evidence_strength` and `branch_coverage` drop to today's
    values when those are lower.
- **Not reproduced.** The entry becomes `unreproduced`, classed as one of:
  - `behaviour`: the verifier saw the C differ from retail;
  - `pool`: the regenerated fixture lacks cases or outcomes;
  - `harness`: anything else.
  - A `whole` behaviour failure gets one bounded triage. A retail-only preflight that completes
    every case confirms a C divergence, and the entry becomes `revoked`.
- **Coverage** never changes.

The libble_mesh verifier didn't record its oracle files until 8aebc924, so the libble_mesh entries
were re-graded at that commit, and their receipts name it.

One summary per batch (`<tier>-<archive>.json`) lists every entry, its result, the labels before and
after, and the triage.

| Batch | Graded | Reproduced | Pool | Behaviour | Harness | Newly revoked |
|---|---:|---:|---:|---:|---:|---|
| A (whole) libbtdm_app | 585 | 542 | 39 | 3 | 1 | `r_llm_scan_start`: retail completes every case, ours reads unmapped memory; ROM-bound, so the mask ROM runs |
| A (whole) libpp | 461 | 461 | 0 | 0 | 0 | |
| A (whole) libmesh | 185 | 165 | 19 | 1 | 0 | none (`esp_mesh_best_effort_tx` was already revoked) |
| A (whole) libphy | 174 | 174 | 0 | 0 | 0 | |
| A (whole) libespnow | 49 | 49 | 0 | 0 | 0 | |
| A (whole) libcoexist | 34 | 34 | 0 | 0 | 0 | |
| A (whole) libble_mesh | 18 | 18 | 0 | 0 | 0 | 3 measured weaker today: strong to partial |
| A (whole) libcore | 4 | 4 | 0 | 0 | 0 | |

The other two `whole` behaviour failures, `r_hci_cmd_received` and
`r_lld_adv_pkt_rx_connect_ind_hack`, were already revoked (`evidence/c3-strength-audit-01`).

## Ratchets

The `unreproduced` ceiling in `tools/strength_audit_baseline.json` rises only by the failures each
batch measures, and every rise is logged in the file's `history`. After that it only goes down. The
raw-receipt floor only goes up.
