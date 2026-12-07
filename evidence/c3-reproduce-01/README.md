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
  - `harness`: anything else, including a fixture that needs searched cases the manifest has no
    pool for.
  - A `whole` behaviour failure gets one bounded triage. A retail-only preflight that completes
    every case confirms a C divergence, and the entry becomes `revoked`.
- **Coverage** never changes.

The batch summaries (`A-libbtdm_app.json`, `A-rest.json`, `A-libble_mesh.json`, `BC-rest.json`,
`BC-libble_mesh.json`, `BC-libbtdm_app_flash.json`) list every entry, its result, the labels before
and after, and the triage.

| Tier | Archive | Graded | Reproduced | Pool | Behaviour | Harness |
|---|---|---:|---:|---:|---:|---:|
| whole | libbtdm_app | 585 | 542 | 39 | 3 | 1 |
| whole | libpp | 461 | 461 | 0 | 0 | 0 |
| whole | libmesh | 185 | 165 | 19 | 1 | 0 |
| whole | libphy | 174 | 174 | 0 | 0 | 0 |
| whole | libespnow | 49 | 49 | 0 | 0 | 0 |
| whole | libcoexist | 34 | 34 | 0 | 0 | 0 |
| whole | libble_mesh | 18 | 18 | 0 | 0 | 0 |
| whole | libcore | 4 | 4 | 0 | 0 | 0 |
| candidates | libbtdm_app_flash | 1,539 | 1,538 | 0 | 1 | 0 |
| candidates | libble_mesh | 1,284 | 1,284 | 0 | 0 | 0 |
| candidates | libbtdm_app | 930 | 869 | 56 | 5 | 0 |
| candidates | libpp | 459 | 459 | 0 | 0 | 0 |
| candidates | libmesh | 375 | 348 | 20 | 7 | 0 |
| candidates | librftest | 218 | 217 | 1 | 0 | 0 |
| candidates | libbttestmode | 217 | 212 | 5 | 0 | 0 |
| candidates | libopenthread_br | 205 | 54 | 0 | 0 | 151 |
| candidates | libphy | 119 | 119 | 0 | 0 | 0 |
| candidates | libsmartconfig | 102 | 101 | 1 | 0 | 0 |
| candidates | libcoexist | 62 | 62 | 0 | 0 | 0 |
| candidates | libwapi | 42 | 42 | 0 | 0 | 0 |
| candidates | libbtbb | 35 | 35 | 0 | 0 | 0 |
| candidates | libespnow | 2 | 2 | 0 | 0 | 0 |
| **all** | | **7,099** | **6,789** | **141** | **17** | **152** |

**What this changed:**
- **Strength:** 6,789 of 7,099 grades reproduce on today's oracle (95.6%), 1,447 of the 1,510 `whole`
  ones among them. Where today's cases cover less than the recorded grade claimed, the label went
  down: 348 `strong` to `partial`, 11 `strong` to `none` and 2 `partial` to `none`. Most of the
  drops are libble_mesh, where 307 regenerated pools reach fewer branches both ways than the
  originals did.
- **Unreproduced, 310 entries:**
  - `pool`, 141: the manifest lists a searched pool, it regenerates, and the fixture still lacks
    cases or outcomes.
  - `harness`, 152: 151 are libopenthread_br bodies whose fixtures need searched cases that
    `oracle/case-manifest.json` has no pool for, so a public tree cannot rebuild their grade.
  - `behaviour`, 17: the four `whole` ones are revoked (`r_llm_scan_start` tonight; three were
    already revoked by the strength audit). The 13 candidate ones are listed, not triaged.
- **Receipts:** C3 raw-derived grading receipts rose from 84 to 6,825; 1,496 remain historical.
- **Verifiers:** the libble_mesh and BLE flash controller verifiers did not record their oracle files
  until 8aebc924 and 15d52823. Their entries were re-graded at those commits, and their receipts
  name them.

## Ratchets

The `unreproduced` ceiling in `tools/strength_audit_baseline.json` rises only by the failures each
batch measures, and every rise is logged in the file's `history`. After that it only goes down. The
raw-receipt floor only goes up.
