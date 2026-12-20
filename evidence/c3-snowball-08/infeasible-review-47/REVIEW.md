<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 47: path-sensitive libmesh domain labels (label_realize.py, screens i-iii)

> Recorded copy: the reviewer's working files (work/, mut/) are not shipped.

Reviewer: independent re-review, 2026-12-20. Clone `reviewer/repo` at 56596735; the oracle and test
files are byte-identical to `proofs/`. I wrote `verdicts-before-package.txt` before reading
`review-package.md` and `report.json`. The package changes none of those verdicts.

Setup:
- I copied review 45's regenerated pools and calleeargs tables into the clone. `mesh_cases.py` and the
  calibration did not change between 5406c748 and HEAD. All 430 pools are byte-identical to
  `pools-s3/calibration.json`.
- Python env: `a local venv` (unicorn 2.1.4).
- I instrumented the verifier's own retail machine (`Machine(realize=True)`, `conditions_begin/end`) for
  every case of all 560 wave50/51 bodies. That is 14,104 cases, 8,562 of them carrying conditions
  (`work/r47.py` → `work/all.jsonl`).
- My realization counts are the verifier's, because I call its code:
  - stub 1,941;
  - global 1,580;
  - arg 1,256;
  - 3,450 cases realized.

## Verdicts

| Item | Verdict |
|---|---|
| (i) stub realization | **(b) sound, (a) UNSOUND: it over-realizes.** It counts any out-of-set a0 that is delivered, even when the body discards it |
| (ii) arg realization | **(b) sound for the code that exists, (a) UNSOUND: it over-realizes.** Every non-log call counts a0..a7 as used, and every return counts a0 and a1 |
| (iii) global realization | **Sound with a minor (a) gap.** A read whose value reaches only a log call or is dead still realizes (12 cases, 2 bodies) |
| Excuse rule (`mismatch_fails` with `realized`) | **NOT SAFE as is.** Over-realized labels excuse in-domain mismatches. A real C mutant is accepted (§2) |
| Decoder | **Correct** on all 110k libmesh instructions: rd and every source register |
| Twins | OK: 0 of 315 twins realize any condition, but they carry none (R-E) |
| Mutants | **6/18 caught** by the three suites (§5) |
| Spot-check, 8 newly unlabelled cases | 8/8 in domain on the screened dimensions (2 caveats) |
| Spot-check, 5 held raises (2 partial→strong) | 5/5 rest on cases whose unrealized conditions provably do not matter |
| Held raises | **Approve all 79** for the current ledger C (§4). R-A and R-B block any further excuse-based grading |

## 1. Realization soundness

### (b) Can an unrealized condition hide a real out-of-domain state? Empirically, no.

I tested this counterfactually (`work/r47b.py` → `work/allb.jsonl`).
- **Method.** For every case and every unrealized condition, I re-ran retail with that condition's
  out-of-domain input replaced by an in-domain one:
  - stub: the slot set to the smallest real result, and out-of-set script steps fixed;
  - global: the field set to its smallest writer value;
  - arg: the wrong registers of the unused site set to that site's constants.

  I then compared the return value, the call trace (with arguments), the arena (replaced bytes masked)
  and the set of executed PCs.
- **Result.** 12,562 substitutions (stub 11,952, global 379, arg 231) gave **0 differences**.
  - The first run showed 54 differences. All were harness artefacts. I had dropped scripts whose values
    were in set, or replaced wave50's `PS_TX_CHECK` model tag (0x5ce50000) in mesh_ps_tx, which drives
    a real-callee model. After I fixed the harness, there were none.

Mechanisms checked by hand:
- **Stub hook.** `_cond_stub` is installed after the family hook at the same stub address. Unicorn
  2.1.4 runs code hooks in FIFO order (`work/hookorder.py`: the second hook sees the first's a0
  write). So it reads the a0 actually delivered, after RET_MAP, `ret_by_cb` scripts, scan, vote and
  router feeds, and per-body overrides. The a1 high word is written after `_observe`, but no checked
  callee has a 64-bit result.
- **Global hook.** It is address-based on the whole arena, with an overlap test, so wider loads and
  computed addresses are caught.
  - No body has overlapping screened fields of different widths (checked against
    `w5x_global_writers.json`).
  - A narrower load of a wider field is compared at full width. That errs towards realizing.
- **Arg tracker.** The cases in the brief:
  - Arithmetic, compares, a store outside the stack, a load base, an indirect target, any callee
    argument and the return are all uses. So "used only after arithmetic" and "used only in a callee"
    are caught.
  - Partial-width reloads are not modelled. A slot is keyed by exact address, so `sw a0,8(sp)` then
    `lbu x,9(sp)` loses provenance. A static scan of libmesh (`work/spill.py`) finds **no** argument
    spill reloaded at a different offset or width.
  - An argument stored into a stack struct whose address goes to a callee is not a use. 4 sites have
    this pattern (`work/spill2.py`): mesh_nwk_process_rootless, esp_mesh_monitor_parent_ie and 2
    local labels. None affects a branch in the body, and the counterfactual shows no effect.
  - This remains latent (R-F).
- **Out-parameters are not screened by (i).** Scripted `(ret, writes)`, feed records, and
  lookup_route's or quick_get's slot-driven writes are outside screen (i). This predates the change
  and is not a regression.

### (a) Can a realized condition still be in domain? Yes, often. This now matters, because realized labels excuse mismatches.

**(i) stubs: "delivered" is not "consumed".**
- The `used` bit in `w5x_stub_callers.json` is a straight-line scan that counts any branch as a use.
  That was conservative when a label only removed evidence. Now it is permissive.
- I tracked each out-of-set delivered a0 with label_realize's own provenance rules (a call, return,
  store or branch counts as a use).
  - **892 stub realizations in 64 bodies deliver a value the body never uses.**
  - In 229 cases this is the case's only realized label and there is no code load.
  - List: `work/stub-unconsumed.json`.
- Counterexample: `mesh_nwk_process_nvs_settings`.
  - At +0x10e it calls `esp_mesh_ap_list_clear`. The next instruction is `beqz s4,…`, and a0 is then
    overwritten (`mv a0,s1`), so the result is dead.
  - Cases 19, 21, 22, 24, 25 and 27–30 are labelled "esp_mesh_ap_list_clear returned 0x1/0xa2/0x101".
  - They are the **only** cases that reach +0x9e … +0x244.
- Others:
  - esp_mesh_insert_child: `esp_mesh_check_nonassociated_children` at +0xb6; the next insn is
    `lhu a5,6(s2)`.
  - _mesh_roots_process_conflict_table: `esp_mesh_remove_conflict_root`, about 100 discarded calls in
    one case.
  - esp_mesh_flush_tcpip_queue: `esp_mesh_discard_context`.
  - esp_mesh_monitor_parent_ie and esp_mesh_map_probe_response: `ieee80211_mesh_quick_set`.

**(ii) arguments: "still live at a call or return" is not a use.**
- `Realizer.step` counts all of a0..a7 at every non-log call, whatever the callee's arity. It counts a0
  and a1 at every return, whatever the return type.
- **217 realized arg conditions (23 bodies)** have a site whose only "uses" are an argument outside
  the callee's arity and/or the return. In 155 cases this is the only realized label.
  - List: `work/arg-weak.json`.
- Counterexamples:
  - `candidate_monitor_timer_start`. If `!g_mesh_self_organized || g_mesh_is_root`, retail tail-calls
    `mesh_disable_parent_switch_monitor` at +0x14. That callee reads no registers
    (`mesh_live_args.json`: `[]`; recorded arity 0), and a0/a1 are never read. Cases 0–11, 26–44 and
    others are labelled "arguments a0 = … : … the body uses them".
  - `esp_mesh_get_conflict_root_state` #4. `beqz a3` → `.L1151` returns 2; a1 is never read. It is
    labelled "a1 = 0x0 … the body uses them" because a1 still holds its incoming value at `ret`.
  - The same return pattern appears in 18 bodies: esp_mesh_sta_connect, ieee80211_mesh_quick_set,
    mesh_update_route_table, mesh_select_parent #4, print_txupQ_pending and others.

**(iii) globals.**
- Only 12 realizations (2 bodies) load an out-of-set value that is dead or reaches only a log call.
- In mesh_select_parent #14 and #15, `s_layer_backoff_times` = 3 is read for a log argument and is the
  only label. A log-only read realizes a global, although R5 says a log-only argument is not a use.
- Every realized global has a recorded read: no phantom realization.

**Value sets.** A realized value can also be branch-equivalent to a real one.
- `_mesh_find_root_competitor` lost 4 sites because the wave51 generic `*_find_*` model returns a
  pointer (arena+0x2f80) for `esp_mesh_ap_list_find_expire`.
- The retail callee returns only 0/1 (disassembly +0x40, +0x50), and the caller only tests `beqz a0`.
- The set {0,1} is right. The fixture model is wrong for this callee. The label is conservative (the
  value is behaviour-equivalent to 1), but the model should return 1 (R-G).

**Reason choice.** The receipt's reason is the first realized condition, even when it is unconsumed and a
code load explains the divergence. Example: `_mesh_roots_process_conflict_table` #16 is excused as
"esp_mesh_remove_conflict_root returned 0x1" (dead), but it also loads code at 0x10003. This is the same
"right label, wrong reason" defect review 45 found.

## 2. The excuse rule: a demonstrated accepted bug

`domain_label.mismatch_fails` excuses a mismatch when any condition is realized on retail's run. That has
three problems:
1. Over-realized conditions (§1a) excuse mismatches in states that are in domain in effect.
2. Realization is measured on retail only, and it is not ordered against the divergence. A candidate
   can diverge before the realizing event, or by skipping it altogether.
3. Any realized condition excuses any mismatch on the case. Nothing ties the condition to the observed
   difference.

**Mutant A (hidden bug):** delete `esp_mesh_ap_list_clear(s_parent_root_children_list);` from the ledger
`mesh_nwk_process_nvs_settings.c`.
- `tools/regress.py` says **accepted**, with 9 mismatches excused, all with "esp_mesh_ap_list_clear
  returned 0x…, not one the callee returns". The returned value is dead in retail, and the candidate
  never calls the function.
- Receipt: `mut/rc3/mesh_nwk_process_nvs_settings.json`; the baseline is `mut/rc2/`.
- This body is one of the 79 held raises.

**Mutant B (partially hidden):** in `candidate_monitor_timer_start.c`, return 0x5a5a on the
not-self-organized path instead of tail-calling the disable function.
- 4 mismatches were excused (cases 26, 28, 42 and 44, "arguments a0 = 0x0 … the body uses them").
- Only unlabelled case 93 caught it. Receipt: `mut/rc1/`.

**Exposure.** These are bodies with code reached **only** by cases labelled by an unconsumed stub or
out-of-arity/return argument realization (`work/weak-only-code.json`). A bug confined to such code is
excused.
- There are **29 bodies**, 15 of them among the held raises: esp_mesh_flush_tcpip_queue,
  esp_mesh_ps_duty_cycle_get_process, esp_mesh_send_rtable_ack, esp_mesh_sta_connect,
  mesh_check_conflict_beacon, mesh_flush_txQ, mesh_nwk_duty_process_remaining,
  mesh_nwk_process_nvs_settings, mesh_nwk_task_main, mesh_process_roots_ie, mesh_process_roots_ie_ttl,
  mesh_recv, mesh_rx_task_main, mesh_send_block_main and mesh_vote_root_candidate.
- mesh_nwk_task_main alone has 1,484 such instruction addresses, 541 of them reached by no strongly
  labelled case either.

**Today's ledger C:** I graded all 79 held bodies (`work/all79/rc`).
- Only 3 mismatches are excused, in `_mesh_roots_process_conflict_table` #16 and #17 and
  `mesh_select_parent` #23.
- All 3 have a screen-(iv) code load on the same run.
- None rests only on a weak realization. So no current C bug is hidden. The hole is latent, as in
  review 45.

## 3. The arg-use provenance tracker (question 2)

- **Decoder.** I compared rd and the full source-register list with objdump `-M no-aliases` for all
  110,402 instructions of the pinned libmesh.a (`work/deccheck.py`). There are 0 mismatches; the only
  differences were artefacts of my parser on branch-target labels.
  - libmesh has no CSR, AMO or F instructions. A `csrr`, which the decoder would treat as rd=0 and so
    keep stale provenance, cannot occur.
  - The tier-2 test checks only loads, stores, `c.mv` and branches. It does not check ALU rd/srcs or
    32-bit `addi rd,rs,0` copies (mutant M2 survives).
- **Tricky RVC.** These are all right: `c.addi4spn`, `c.lw` and `c.sw` offsets, `c.lwsp` and `c.swsp`
  offsets (M12 is caught by tier 2), the `c.jal` immediate, `c.jr` and `c.jalr`, `c.add` and `c.mv`
  distinguished, and `c.addi` with imm 0 as a copy.
- **A register passed to a callee** counts as a use whether or not the callee reads it. This is the main
  over-realization; use the callee's recorded or live arity (R-B).
- **Stores later read back.**
  - A stack spill keeps provenance by exact address.
  - A non-stack store counts as a use at the store, which is conservative.
  - A stack struct passed by address is not a use (R-F, latent).
- **Partial-width uses.**
  - `andi`/`zext.b` of a flagged register is a use, so a case differing only in masked-off high bits
    realizes. That is over-realization for sub-word parameters; real callers zero- or sign-extend.
  - A partial reload of a spilled word loses provenance, but there is no instance in libmesh.

## 4. Spot-checks

### 8 of review 45's newly unlabelled cases (random, seed 47; `work/spot8.json`; traces `work/trace.py`)

| Case | Old label | What the run does | Verdict |
|---|---|---|---|
| esp_mesh_compute_my_votes #24 | match_self 0xffffffff | `lbu 4(a0)`=0, returns 0 (empty list); match_self never called; a0 is an arena address (site passes addr) | in domain |
| mesh_set_parent #36 | chm_check_channel_is_valid 0x402e00 | argument-reject path, returns 0x4008; reads g_mesh_ext_cfg+200=0 and g_log_level=0; no checked stub called | in domain on the screened dimensions. Args are unconstrained (both sites non-constant) |
| esp_mesh_process_mcast #15 | delivery_toSelf 0x1 | g_is_mesh_started=1 (in set), is_mesh_child → 1 (in set), returns 0x4015 | in domain |
| mesh_xon_process_disconnected #40 | discard_context 0x1 | g_log_level=1, returns 0x4008; a3=2 is not live | in domain |
| esp_mesh_map_stop_beacon #16 | s_is_probe_requested 3 | field never read; esp_mesh_appie is an arena pointer; quick_get is unconstrained | in domain |
| esp_mesh_scan_done #35 | g_is_standalone_sta 2 | field never read; g_mesh_topology=1, mesh_malloc → 0 (real failure), flush_scan_result → 0 (in set) | in domain |
| mesh_root_process_disconnect #32 | sta_connect 0x1 | +0x86 g_mesh_is_root=0 → return 0; sta_connect never called; a2 is an arena address (site addr) | in domain |
| esp_mesh_is_scan_allowed #11 | s_mesh_scan_req 3 | g_mesh_self_organized=3 → `bnez` → return 0; .LANCHOR26 never read | in domain (see caveat) |

Caveats: unscreened fields can hold impossible values. g_mesh_self_organized=3 here, and
g_mesh_topology=0x402980 in try_layer #25. In both cases only zero versus nonzero is tested, so the
behaviour equals the real value 1. This is the census scope (escaping and initialized objects are
unconstrained), not a regression.

### 5 held raises (case-edge receipts in `work/held/`; gained sites and contributors in `work/held-gained.txt`)

For each raise I compared the sites that are two-way using cases unlabelled now with those that are
two-way using cases unlabelled under review 45's static labels. The counts reproduce `report.json`
exactly.

1. **mesh_ps_set_new_duty (partial → strong), 8 → 12.** Contributors are cases 12, 13, 15, 20 and 21:
   a1 non-NULL, a2/a3 arena pointers. Site 0 (mesh_nwk_duty_post_event+60) passes a1 non-constant and
   a2=a3=0. With a1≠0, retail never reads a2 or a3; they are read only at `.L738`, when a1==0.
   Counterfactual a2,a3→0: identical. **In domain.**
2. **mesh_select_parent_try_layer (partial → strong), 14 → 18.** Contributors 14, 17, 25 and 26 have
   s_layer_backoff_times = 3/0x37/2. Its only reads, at +0x7a and +0xe4, are on log paths these cases
   do not take. In #25, g_mesh_topology=0x402980 is tested only by `bnez s4`, so it equals 1.
   Counterfactual: identical. **In domain.**
3. **mesh_add_invalid_rc (partial → strong), 4 → 6.** In contributors 1, 3, 5, 7 and 9 the
   esp_mesh_ap_enqueue slot is out of set, but the stub is never called (#3: early 0x4008 return after
   the log). Counterfactual: identical. **In domain.**
4. **mesh_nwk_process_nvs_settings, 5 → 11.** Contributors 14, 17, 18, 20 and 26 return at +0x16 before
   the list-clear call; s_parent_root_children_list[4]==0. Counterfactual: identical. **The gained sites
   are in domain.** But this is the body where Mutant A is accepted: its +0x9e…+0x244 region is
   reached only by falsely realized cases.
5. **mesh_nwk_task_main, 1 → 38.** It has 57 contributor cases, all with unrealized stub and global
   conditions. Its counterfactual substitutions all showed no influence. **In domain.** It has the
   largest weakly-labelled-only region (§2).

(Also checked: print_txupQ_pending (partial → strong), 11 → 12. Contributor #16 has a1=NULL and a2=2,
both log-only, matching site 0 otherwise; a0 is a MAC pointer read bytewise.)

### Recommendation on the 79 held raises: **approve all 79** for the current ledger C

- Every gained site rests on unlabelled cases.
- Across all 560 bodies, no unrealized condition influences retail (§1b).
- 5 of 5 hand-checked raises (6 with print_txupQ_pending) hold.
- No excused mismatch in these bodies rests on a weak realization (§2).

Add an audit note to the 15 exposed bodies listed in §2 and re-grade them after R-A and R-B. If you prefer
not to rely on the "current C only" argument for evidence strength, hold just the two partial→strong
bodies that have weakly-labelled cases, mesh_nwk_process_ie_change and print_txupQ_pending, until R-A and
R-B land. The other four partial→strong raises have no weakly-labelled cases.

## 5. Tests and mutants

Existing suites:
- `tools/test_label_realize.py`: 14/14 pass, including the objdump tier and both integration tests.
- `tools/test_w5x_stub_domain.py`: 17 pass, 2 skipped.
- `tools/test_image_load.py`: 10/10 pass.

My 18 mutants are in `mut/mutants.py`; per-mutant JSON is in `mut/M*.json` and the log in
`mut/mutants.out`. "Caught" means a non-NegativeControls test of the three suites failed. Each mutant was
graded in a hard-linked copy of the tree.

| | Mutant | File | Result |
|---|---|---|---|
| M1 | stub hook reads the RET slot instead of the delivered a0 (ignores scripts and feeds) | verify.py | **missed** |
| M2 | 32-bit `addi rd,rs,0` is not a copy | label_realize | **missed** |
| M3 | reload from a spill slot loses provenance | label_realize | caught |
| M4 | `LOG_CALLEES = ()` (log uses count) | label_realize | **missed** |
| M5 | a1 is not used at return | label_realize | **missed** (anchor-only) |
| M6 | global hook fires only on exact-address 16-bit loads | verify.py | **missed** |
| M7 | calls do not clobber caller-saved provenance | label_realize | caught |
| M8 | a load base is not a use | label_realize | caught |
| M9 | an indirect call/jump target is not a use | label_realize | **missed** |
| M10 | a store base is not a use | label_realize | **missed** |
| M11 | a load result inherits the base's provenance | label_realize | **missed** |
| M12 | `c.swsp` offset drops bits 7:6 | label_realize | caught (tier 2) |
| M13 | "jump within body" range extended by 4 KiB | label_realize | **missed** (anchor-only) |
| M14 | only the first ALU source is a use | label_realize | **missed** |
| M15 | every store counts as a spill | label_realize | caught |
| M16 | global realized only on same-width loads | verify.py | **missed** |
| M17 | a copy merges stale destination provenance | label_realize | **missed** (anchor-only) |
| M18 | unrealized conditions still roll back edges | verify.py | caught (integration) |

Catch rate: **6/18**. Uncaught: M1, M2, M4, M5, M6, M9, M10, M11, M13, M14, M16 and M17.
- Nothing tests the verify.py glue except one integration test, which only checks that a global is not
  read. The stub hook (M1) and the global hook (M6, M16) are untested.
- There are no facts for log-callee wiring, a1 at return, indirect targets, store bases, second operands
  or the body range.

## 6. Required changes

- **R-A (blocking for excuses).** Excuse only *consumed* realizations.
  - Stub: track the delivered out-of-set a0 (and a1 for 64-bit results) with the Realizer, and realize
    only if it is used. Better, replace `w5x_stub_callers.json`'s branch-means-used scan with this.
  - Global: realize only if the loaded value is used and the use is not log-only.
  - Add Mutant A (nvs_settings without list-clear) as a negative control that must FAIL.
- **R-B (blocking for excuses).** Arg uses:
  - at a call, count only the callee's live argument registers (`mesh_live_args`/LIVE_ARGS/ARITY;
    treat an unknown callee as all of a0..a7);
  - at a return, count a1 only for 64-bit returns and a0 only for non-void bodies (`TARGETS[name][1]`);
  - add Mutant B and esp_mesh_get_conflict_root_state #4 as facts.
- **R-C.** Tie the excuse to the divergence.
  - At minimum, re-run the case with the realized out-of-domain value replaced by an in-set one (a
    dynamic twin from the realization point), and require the candidate to match retail there.
  - Or require that the candidate's first observable divergence come after the realizing event.
  - Never excuse a candidate that skips the realizing call (Mutant A).
- **R-D.** Choose the label reason from the realization that explains the mismatch: a code load, then a
  consumed realization, rather than the first in condition order.
- **R-E.** Attach conditions to twins, too. Today 0 twins realize, but that holds only by construction
  of the static fixes and is unchecked.
- **R-F.** Model stack aggregates: an argument stored into a stack slot whose address is later passed to
  a callee, and reloads that partially overlap a slot. No instance today; make the assumption checked
  (`work/spill.py`, `spill2.py` as a test).
- **R-G.** wave51's generic `*_find_*` pointer model should not apply to `esp_mesh_ap_list_find_expire`
  and other 0/1-returning finders. Return a real value.
- **R-H.** Tests: add facts and mutants for M1, M2, M4–M6, M9–M11, M13, M14, M16 and M17, including
  tests of the verify.py glue (stub hook order with a script and a feed; global hook on wider and
  narrower loads). Extend tier 2 to compare ALU rd and srcs, as `work/deccheck.py` does.

## Peer-reachable retail issues

None found. This review touched only emulator labelling and grading.

## Reproduce

```
cd reviewer/repo; source esp/esp-idf/export.sh; PY=a local venv/bin/python; export PYTHONHASHSEED=0
$PY -B tools/test_label_realize.py -v; $PY -B tools/test_w5x_stub_domain.py; $PY -B tools/test_image_load.py
cat ../work/bodies.txt | xargs -P12 -n4 $PY -B ../work/r47.py ../work/img ../work/out    # realization + use tracking
cat ../work/bodies.txt | xargs -P12 -n4 $PY -B ../work/r47b.py ../work/img ../work/outb  # counterfactuals (b)
cd ../work; python3 an1.py; python3 an2.py; python3 an3.py        # stub-unconsumed / arg-weak / weak-only code
python3 deccheck.py ../repo/oracle/rv32/label_realize.py libmesh.dis   # decoder vs objdump
cd ../mut; python3 -B run_mutants.py                               # 18 mutants
# Mutant A: edit mut/cand/targets/.../mesh_nwk_process_nvs_settings.c (drop the list clear), then
#   python3 -B tools/regress.py mesh_nwk_process_nvs_settings --receipts ../rc3 --report ../rc3/report.json
```
