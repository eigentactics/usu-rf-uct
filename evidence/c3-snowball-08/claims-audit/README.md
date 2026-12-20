<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Claims audit 2026-12-19: libmesh strength and the unpublished search pools

The coordinator ruled on 2026-12-19, and `tools/claims_audit_demote.py` applied the ruling.

## Method: two trees from main

| Tree | Searched pools | Generated `calleeargs_*.json` tables |
|---|---|---|
| DEV | the 433 development `oracle/rv32/mesh_cases` pools (not published; the regenerate script's searches stop on wall-clock budgets, so regenerated pools differ) | copied in |
| CLEAN | only the 3 tracked mesh_cases files | copied in |

`tools/regress.py --archive libmesh.a` ran in both trees. `rows.json` lists every libmesh body with
its ledger class, plus each tree's outcome and its both-ways and total site counts.

**Caveat.** A clean clone's tier 2 does not build the generated `calleeargs_*.json` tables, so
both trees got them copied in. CLEAN therefore means "without the searched pools". That isolates
the dependency the audit is about, but it is not literally a fresh clone.

## Findings

- **Strong, 302.** All 302 are accepted in DEV.
  - 174 fail to grade in CLEAN (infrastructure_failure).
  - 7 grade in CLEAN with one fewer both-ways site. All are public getters.
  - These 181 have counted arms reached only by the unpublished, unscreened mesh_cases search
    pools.
  - The other 121 grade identically in CLEAN: 61 are branchless and 60 keep every arm.
- **Unreproduced, 44.** In DEV: 38 infrastructure_failure, 5 behavior_failure, 1 accepted. In
  CLEAN: all 44 infrastructure_failure.
- **Partial, 211.** In DEV: 210 accepted, 1 infrastructure_failure. In CLEAN: 37 accepted, 174
  infrastructure_failure.

## Ruling and changes

- The 181 go strong → partial. Each ledger entry gets `strength_hold`: "counted arms depend on
  unpublished, unscreened mesh_cases search pools (2026-12-19 audit); restore after pool pinning +
  domain screen". It also gets a notes line naming the audit, as `tools/grade_receipts.py`'s claim
  check requires.
  - `tools/ledger_sync.py` keeps a held entry partial (`tools/test_ledger_sync.py`,
    `test_strength_hold_keeps_partial`).
  - Coverage (whole/candidate) is unchanged: reach is a separate axis.
- The 5 behavior-failure bodies stay unreproduced, each with a note: scan_result_print,
  mesh_select_router, mesh_parent_select_done, _mesh_roots_process_conflict_table,
  esp_mesh_parse_conflict_assoc_ie. The libmesh domain screen will decide whether the searched
  inputs they fail on are in domain. A mismatch on an in-domain input is a C bug, to be fixed or
  revoked.
- The 121 stay strong for now. The screen will label base cases later.
- Next: pin the pools (iteration-budgeted searches, a tier-2 sample), build the libmesh domain
  screen, regrade, then lift holds body by body.
