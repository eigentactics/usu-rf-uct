<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Path-sensitive libmesh domain labels (review 45 R1, R4, R5, R6), for review 47

Review 45 (`../infeasible-review-45/REVIEW.md`) found that screens (i) and (iii), and partly (ii), labelled
a case from its static memory, by what the body could do rather than what the run does. Labels now depend
on what the retail run actually does. The step-1 batch already restricted `mismatch_fails` to realized
labels and dropped screen (iv)'s read-only branch.

## 1. Conditions, realized on the run

`targets._w5x_stub_domain` keeps its static checks for twins, as before, but no longer labels a case. It
attaches conditions (`domain_label.conditional`), and the retail machine (`verify.py`, `realize=True`, on
wave50/wave51) decides which happen (`oracle/rv32/label_realize.py`):

| Condition | Attached | Realized when |
|---|---|---|
| stub | every checked callee (exact set) | the stub is called and the a0 it delivers at its `ret`, after RET_MAP, `ret_by_cb` scripts and feeds, is out of set (R4). The hook is registered after the family's, so it sees the delivered value |
| global | every screened field | retail loads from the field's bytes, and the field's value at that load is out of set |
| arg | when no real call site matches the arguments: for each site, the registers that differ from it | for every site, the body uses one of those registers' incoming values |

**Argument uses.** Values are tracked by register provenance (`Realizer`), not by value equality.
- These keep the provenance and are not uses: copies, stack spills and reloads.
- These are uses: a branch, an address, arithmetic, a store outside the stack, an argument to a non-log
  callee, and the return value.
- An argument to `wifi_log`, `mesh_printf` or the `_log_write` slot is not a use (R5). This covers the
  `__LINE__` arguments.

**Image addresses.** "addr" registers now admit image addresses, because real callers pass `__func__`
(R5).

**The decoder** covers RV32IMC. Tier 2 checks it against objdump on every load, store, move, branch and jump
in the pinned libmesh.a.

**Rules that now hold:**
- Only a realized condition labels a case. The first realized condition gives the reason; a screen-(iv)
  code load follows.
- Only realized labels excuse a mismatch (`mismatch_fails`, step 1).
- Each case's attached but unrealized conditions are recorded in the receipt (`unrealized_conditions`),
  so the regrade report can show what each body gains back and why (coordinator addition).

## 2. Tests

- **`tools/test_label_realize.py`, tier 1:** the `Realizer` on hand-encoded sequences:
  - a copy then a branch is a use;
  - a log-only argument is not;
  - a spill and reload keeps provenance, and a spill alone is not a use;
  - an overwrite before any use ends the provenance;
  - calls, returns, pointers and stores are uses;
  - jumps within the body are not;
  - the site rule, and the compressed decode.

  Each fact has a source mutant it must catch.
- **`tools/test_label_realize.py`, tier 2:**
  - the decoder against objdump;
  - the integration test: mesh_select_parent base case 2 (review 45's empty-list counterexample) carries
    an unrealized `s_layer_backoff_times` condition and no label;
  - `ImageLoads.from_elf` on a linked image (R6).
- **`tools/test_w5x_stub_domain.py`:** it keeps checking that the static screens pick the right
  candidates, by evaluating the attached conditions as if realized (`candidate_reason`).
- **Review 45's surviving mutants M3, M5, M6, M7 and M8** target the read-only branch's taint, object-bound
  and arena code, which step 1 removed. They are moot: that code no longer exists.

## 3. Regrade of all 560 libmesh bodies

See `report.json`. The regrade was made from a clean tree at the code commit, on the pinned pools; the
baseline is step 1's grade.

**Outcomes:**
- 78 accepted bodies gain both-ways sites, 276 in all.
- `esp_mesh_process_options` goes infrastructure_failure → accepted.
- 2 accepted bodies lose sites to realized R4 labels:
  - `_mesh_find_root_competitor`, 46 → 42: `esp_mesh_ap_list_find_expire` delivers a pointer, but its
    set is {0,1};
  - `esp_mesh_flush_scan_result`, 1 → 0: the scan feed's `esp_wifi_scan_get_cur_ap_record` returns 1,
    which no path returns.
- The other 479 are unchanged. Labelled mismatches are still reported in 8 bodies, all realized.

**Against review 45's list of 1,267 unrealized cases:**
- 989 are now unlabelled;
- 269 lie in bodies that fail, whose receipts list no labels;
- 9 are labelled by a different, realized condition (R4, or a screen-(iv) code load).

**Ledger:**
- The 2 lowerings are applied, with receipts from `grade_reproduce` at the code commit. One is
  `esp_mesh_flush_scan_result` strong → partial, with an audit note.
- The 79 raises are held for per-body approval (`report.json` `held_raises`; each body's `ledger` row gives
  the change). As before, nothing is applied to bodies that stay failing.
