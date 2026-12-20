<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 47 R-A..R-H: consumption-based label realization (for review 49)

Review 47 (`../infeasible-review-47/REVIEW.md`) found that path-sensitive labels over-realize: a delivered
stub result the body discards, an argument still live at a call or return. Its required changes R-A..R-H are
built here, test-first. **R-C is out of scope by coordinator ruling (option 1):** a realized stub, global or
argument condition labels a case (its outcomes do not count) but excuses no mismatch. Only screen (iv)'s code
load excuses, as since review 47 step 1. This batch therefore changes grading coverage, not the excuse rule.

## 1. What changed

| Item | Change | Where |
|---|---|---|
| R-A stubs | An out-of-set delivered a0 (a1 too for the 64-bit `hal_get_tsf_time`, `__extendsfdf2`) is tagged in the Realizer and realizes only when the body uses it. A stub called from outside the body (its RA outside) cannot be tracked and realizes on delivery, as before (counted: `realized_outside_body`). The static `w5x_stub_callers.json` scan stays as the trigger that attaches the condition | `label_realize.Session.on_stub` |
| R-A globals | A body load overlapping the field (any width or offset) while its value is out of set tags the load's rd; realized only on a non-log use. A load outside the body realizes on the load | `Session.on_read` |
| R-B calls | At a call or tail call, only the callee's live argument registers (`mesh_live_args.json` through the fixture address map) are uses. A callee with no record counts as reading a0..a7 and is counted (section 3) | `Realizer._call` |
| R-B returns | At `ret`, a0 only for a non-void body and a1 only for a 64-bit one (`TARGETS[name][1]`, `returns_of`). Limit: libmesh's catalog types almost every body `uint32_t`, so a0 still counts at every libmesh return; the over-approximation errs towards labelling | `Realizer.step`, `returns_of` |
| R-D | The label is `domain_label.case_label`: a static label, else the code load, else the first realized condition | `domain_label.py`, `verify.py` |
| R-E | Twins carry their own conditions (`targets._w5x_stub_domain`) and are marked `domain_twin`; a twin that realizes one is recorded as `twins_realized` in the receipt | `targets.py`, `verify.py` |
| R-F | Stack provenance is byte by byte, so a partial reload keeps the bytes it covers. A callee passed a stack address (in a live register) uses every tracked stack byte at or above it (counted: `stack_aggregates`) | `Realizer` |
| R-G | `esp_mesh_ap_list_find_expire` returns 0/1 (retail: 0 at +0x4, +0x40, +0x4c; 1 at +0x50, mesh_common.o) instead of the generic `*_find_*` node pointer. `esp_mesh_ap_list_find_invalid` returns a byte flag, so it keeps the generic model | `wave51_callbacks.ZERO_ONE_FINDERS` |
| R-H | Section 2 | tests |

`verify.py`'s hooks now only read the machine (delivered a0, RA, the loading PC and the instruction there)
and report to `label_realize.Session`, which decides. Each receipt gains `realization` (cases, unknown-callee
calls and names, stack aggregates, outside-body realizations).

## 2. Tests

- **Facts** (`tools/test_label_realize.py`, each with a negative-control mutant that must fail it). copy32 (M2),
  log_callees (M4), return_registers (M5), callee_arity, indirect_target (M9), store_base (M10),
  load_result_fresh (M11), body_end (M13), second_operand (M14), copy_replaces (M17), stack_aggregate (R-F),
  stub_consumed (R-A, M1's rule), global_overlap (R-A, M6 and M16's rule). The existing facts were kept,
  re-anchored to the new decode format.
- **Wiring** (M18, R-D). `verify.py` passes only the realized reasons to `case_label` (checked on its AST),
  and `case_label` puts a code load first.
- **GlueOnUnicorn** (tier 2, `tools/label_realize_glue.py`). `verify.Machine`'s own hook methods run on real
  Unicorn programs:
  - A fixture hook added first delivers a0 = 0x55 while the RET slot holds 0. The realization sees 0x55 (M1),
    and nothing is realized when the body overwrites a0 first.
  - A word load overlapping a 2-byte field from below, and a byte load inside it, realize; a load past it does
    not. The read hook sees the loading instruction's PC.
- **DecoderAgainstObjdump** (tier 2). Every instruction of the pinned libmesh.a against
  `objdump -M no-aliases`, now including load/store width and ALU rd and srcs: 62,687 instructions (26,344 ALU),
  no mismatch.
- **Integration** (tier 2):
  - candidate_monitor_timer_start cases 26, 28, 42 and 44 (Mutant B's site: the arity-0 tail call at +0x14) are
    no longer labelled "arguments";
  - esp_mesh_get_conflict_root_state base case 4 is not labelled by a1 at `ret`;
  - the receipt carries `realization`, and no twin realizes.
- **Mutation suite** (`tools/label_realize_mutants.py`, `tools/test_label_realize_mutants.py`). Review 47's
  M1–M18 re-anchored, plus M16b (the read hook given the next PC), RA1 (realize without a use), RB1 (no arity)
  and RD1 (condition before code load): 22 mutants. Each is graded in a hard-linked copy of the tree. All 22 are
  killed at tier 2; tier 1 alone kills 18, and M1, M6, M12 and M16b need tier 2.
- **Mutant A/B** (`CandidateMutantsFail`) still fail, as negative controls.

Also in this batch:
- **Review 48 follow-ups.**
  - The hang was mutant M6 (a retried item re-posted forever). `f_run_bounded` proves `run()` ends with
    'budget' after MAX_SWITCHES steps.
  - A control whose run times out fails the mesh-chain mutation suite explicitly ("timed out"); it is never
    counted as a kill.
- **Tier gating (lane 1's report).** `tools/check.sh` runs tier 2's unit tests with `C3_CHECK_TIER=2`. Tests
  that need tier 2's build products run only under it: `CandidateMutantsFail`, and the two R-B integration
  tests. `check.sh 1 2` with ESP-IDF sourced now skips them in the tier-1 pass, and tier 2 still fails loudly.

## 3. Regrade (all 560 libmesh bodies; `regrade-compare.json`)

Main (72c2cd14) and this branch were graded in clean trees with the same pinned pools.

| | main | R-A..R-H |
|---|---|---|
| outcomes | 520 accepted, 40 infrastructure | identical, body by body |
| labelled cases | 2,780 | 2,246 (535 unlabelled, 1 newly labelled; 81 bodies change) |
| two-way branch sites | | +379 in 38 bodies (mesh_nwk_task_main +241); none lost |
| one-way sites reached only by labelled cases | 1,523 | 1,054 |
| twins that realize a condition | | 0 |

The 4 sites of `_mesh_find_root_competitor` that review 47 traced to the generic finder model are back (R-G).

**Unknown callees (R-B, coordinator's check).**
- 9,159 calls in 51 bodies fall back to "reads a0..a7". 8,009 of them are in `_mesh_roots_process_gone`, whose
  loop calls three image-local helpers.
- The 74 distinct targets: 61 are image-local functions with no fixture record (bare addresses in the receipt);
  13 are named fixture callees missing from `mesh_live_args.json` (`esp_wifi_disconnect`, `esp_wifi_connect`,
  `esp_mesh_send_event_internal`, `sprintf`, `mesh_get_vnd_roots_len`, ...).
- The fallback errs towards realizing (labelling).
- Stack aggregates: 11. Realizations outside the body (a stub or load not trackable from the body): 27.

No ledger value changes in this batch. Raising bodies on the gained coverage waits for review 49 and a
coordinator-approved regrade.

## 4. Not done / limits

- R-C (tying an excuse to the divergence): a later, separately reviewed batch, if the remaining labelled
  mismatches make it worth it.
- The static `w5x_stub_callers.json` scan still decides which stub conditions are attached; consumption now
  decides realization.
- Return types: catalog types are generic for libmesh (R-B returns above).
- Image-local callees have no live-argument records; extending `mesh_live_args.py` to them would shrink the
  fallback.
