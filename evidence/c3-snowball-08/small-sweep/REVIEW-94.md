<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
<!-- Review 94 verdict as delivered, with quoted retail instructions paraphrased and the reviewer's
scratch paths left as written; the controls it names are in controls/. -->
# Review 94: small-sweep libmesh proofs (claude/small-sweep d4869acc)

Reviewer: independent review 94, 2026-12-22. Read-only on the repo; all work in `~/scratch/review-94/`.
Inputs: worktree `~/code/github/usu-rf-uct-wt/small-sweep` at d4869acc,
`evidence/c3-snowball-08/small-sweep/`. All 17 pinned archives pass `sha256sum -c` against
`tools/c3-radio-archives.sha256` (ESP-IDF v6.1.1, `git describe` v6.1.1); `libmesh.a` 5158635a…0c70.
Rules read: README, c3-reach COORDINATOR-NOTES (reviews 02/05 class B and the amended domain sentence,
review 07 non-NULL chains, review 16 guarded value + constant, review 70 [P-abort-PMP], review 71 and
a1222-n80 lifecycle, review 78 guarded-args (REVIEW-78.md), review 84 classes F/B (libphy
PROOF-constant-args.md at 69572025), the 2026-12-19 mesh pool ruling).
Light work only (under 1 GB); no process was started that outlived its command.

## Summary

| Item | Verdict |
|---|---|
| PROOF-guarded-args.md, 14 sites | **APPROVED, all 14** |
| PROOF-constant-args.md class F, 5 sites | **APPROVED, all 5** |
| PROOF-constant-args.md class P, 8 sites | **APPROVED, all 8** (each re-derived by hand) |
| Class P as a lemma | **ACCEPT in principle; pathconst.py CHANGES before reuse** (signed/unsigned defect in `decide`, below; no verdict here changes) |
| PROOF-log-slot-B.md, 9 sites | **APPROVED, all 9**, with one text fix (point 2) |
| Promotions | `esp_mesh_send_root_switch` OK. `ieee80211_init_mesh_assoc_ie` and `mesh_coding_ie_key`: OK only together with two more sites (0xa, 0x6) whose counted NULL arm rests on an out-of-domain witness (finding F2). `esp_mesh_ap_list_find_invalid` stays under the pool ruling, as the README says. |

## 1. Caller completeness, re-derived (all three proofs)

My own scan (`tools/census.py`, readelf over every member of the 17 archives, 440 members, no duplicate
member names): every relocation that names one of the 21 bodies, its section symbol, or any symbol
(`.L*`) inside its section from another section.
- Every body is alone in its `.text.<name>` section (section size = symbol size, start 0, GLOBAL).
- 53 references in all, every one `R_RISCV_CALL` from a `.text.<caller>` section. No HI20/LO12,
  `R_RISCV_32`, JAL, section-symbol or cross-section `.L` reference. The lists match guard-rows.txt
  exactly (my rerun of the guardnn_pmp loop over the same 26 blocks: 0 differences).
- `grep -rlw` of all 21 names over the whole ESP-IDF v6.1.1 tree outside `lib/` (all file types,
  including `components/esp_rom/esp32c3/ld/`): no hit. `nm` of the rev0/rev3/rev101 ROM ELFs: no hit.
  No address of any body is formed, so neither ROM nor a table can reach them.
- Callers of the class F/P bodies: the only non-call references into them are task/callback entry
  addresses at offset 0 (`mesh_nwk_task_main`, `mesh_tx_task_main`, `mesh_xon_task_main`,
  `esp_mesh_wifi_recv_cb`, `esp_mesh_get_vnd_roots_len`) and `mesh_nwk_task_main`'s own jump table in
  `.rodata.mesh_nwk_task_main`. No mid-body entry; the constants are `li` inside the callers, so the
  callers' own entry arguments do not matter.
- Tools reused unmodified: `guardnn_pmp.py`, `guardnn.py`, `callers.py` and `rd.py` have no change since
  3691679e (the review 78 snapshot).

## 2. PROOF-guarded-args.md (14 sites): APPROVED

argtests.py reproduces the origins (my rerun, my own sites file). Hand checks of every site and caller:

| Body / site | Non-NULL at every call because |
|---|---|
| `esp_mesh_ap_list_update_invalid` 0x12 (a1) | both calls pass `.LANCHOR53` (a defined local object; review 07 rule b) |
| `esp_mesh_best_effort_tx` 0x8e (a0) | `a0 = s0`, a `tx_task_main` result; the NULL path (0x262→0x43c→0x474) reaches a word load at offset 0 of `s0` (0x4f2) before the call; [P-abort-PMP]. Plain callers.py: NOT-NN, guardnn_pmp: NN (as the proof says). xon task the same shape |
| `esp_mesh_get_conflict_root_state` 0x1d4 (s1 = a1) | all four calls pass a stack address (`sp+4`, `sp+8`, `sp+8`, `sp+72`) |
| `esp_mesh_process_bcast` 0x6e, `_mcast` 0x66 (a0) | `a0 = s2` = the caller's entry a0, tested non-zero at +0x8e; s2's other definitions (log slots at +0xae, +0x106) leave through +0x6c |
| `esp_mesh_push_to_tcpip_queue` 0x1c (a0) | guards (guardnn NN, plain) |
| `ieee80211_init_mesh_assoc_ie` 0xc (a1) | `a1 = sp+4` |
| `mesh_coding_ie_key` 0x8 (a1) | both calls pass `.LANCHOR5` (defined, addend 0) |
| `mesh_process_mgmt_root_switch` 0x62/0xb8, `_root_waive` 0xb8 | `s0`/`a0` byte-loaded at offset 0 (and 1, 2) before the transfer; a1 = that + 3 (review 16 rule) |
| `mesh_select_parent` 0x16/0x68 | `.LANCHOR35` / `.LANCHOR34` |
| `scan_result_print` 0xe (a1) | `sp+116` at both calls |

[P-abort-PMP] obligations hold as stated (offsets 0..2 from a non-sp base, ordinary flash loads in the
mesh tasks, no fault outcome counted).

## 3. PROOF-constant-args.md class F (5 sites): APPROVED

Re-derived by hand: `scan_result_print` 0xd8 and 0x196 (non-zero and zero tests of `s0`), `s0` a copy of `a0` at 0xc0 with
no redefinition on any path to them (0x19c is after 0x196; no back edge); both callers load the constant 0 into a0.
`_mesh_check_window_close_expire` 0x2 and `esp_mesh_operation_rxseqno` 0x2c: an unsigned compare of a0 with 1 at entry,
callers pass 0 and 1 (`li` right before each call). `mesh_nwk_check_conflict_roots` 0x10a: `s3 = a0`
(0xbc), the unsigned compare of 27 with s3 is reached only when `s3 <= 29`; callers 28/29 take 0x160, 30 never reaches it.

## 4. Class P (8 sites): APPROVED; lemma ACCEPT with tool CHANGES

**Each site by hand** (the walk's verdicts do not depend on any join, loop or call effect: mutants P1 and
P2 below leave all 31 real rows unchanged; every decisive test compares small non-negative constants):
- `mesh_nwk_check_conflict_roots` 0x114: reached only via the taken arm of the unsigned compare of 29 with s3, i.e. s3 > 29; s3 = 30 → 0x118.
- `mesh_update_route_table` 0xac: a switch on a1 (equal-1, equal-2 and zero tests); reached only if a1 ∉ {1,2}; a1 = 0 → 0x276.
- `_mesh_roots_process_conflict_table` 0x6a: reached only if a0 ≠ 2 (0x3a); callers' joins: constants 2 and 3 loaded on two paths to the same call; 3 → 0x6e.
- `esp_mesh_ap_list_find_invalid` 0x78: switch on s2 = a0 (2 → 0x34, 3 → 0x4a); 1 → 0x7c.
- `esp_mesh_send_root_switch` 0x7c: reached only if s0 = a1 ≠ 0 (0x5a); `a4 = 1` (0x32, not rewritten); a1 = 1 → 0x80.
- `mesh_nwk_process_child_event` 0x1a: an unsigned range test of a0 - 15 against 1 diverts 15/16 to 0x28; 3 → 0x1e.
- `mesh_tx_tid_stop` 0x15e: reached only via the non-zero arm of the `s0` test (0x22); s0 = 1 → 0x162.
- `scan_result_print` 0x1a0: reached only after the zero test of `s0` (0x196) falls through, i.e. s0 ≠ 0; both callers pass 0, so the site is unreachable in domain. Note for the ledger text: this entry approves "site unreachable" (both arms), not one excluded arm.

**The lemma.** Sound in design: the per-constant forward walk knows values only from `li`/`mv`/`addi`
without relocations; every other write, every load and every call (for ra/t*/a*) gives unknown; joins
intersect; only a branch with both operands known is pruned; an indirect jump without a table fails
closed. Memory is never consulted, so memory-carried values, callbacks and concurrency cannot break
it; callee effects reduce to the psABI callee-saved premise (review 90 measured it). Loops converge
by intersection (control `pc_loop`). Path sensitivity is limited to pruning on known operands, which is
an over-approximation, so it is sound together with a complete caller census (P1) and sound call-site
value sets (callconst.py).

**Defect (CHANGES before the tool or broadconst.py is reused).** `pathconst.decide` compares
`beq`/`bne`/`beqz`/`bnez` on raw Python ints, while `li` and the entry constant stay signed (e.g. -1)
and `addi` results are masked to 32 bits (0xffffffff). The same register value then compares unequal:

| Control (`c94b.S`) | Truth | pathconst.py | fixed |
|---|---|---|---|
| `pc_neg`: a0 = -1; `li a5,0; addi a5,a5,-1; beq a5,a0` | always taken (0xa) | 0x8 only (**unsound**) | 0xa |
| `pc_neg2`: a0 = 2047; `li a5,-1; addi a4,a0,-2048; beq a5,a4` | always taken (0xc) | 0xa only (**unsound**) | 0xc |

Fix (`~/scratch/review-94/ctl/fix/pathconst.py`): mask `li` values and the entry constant to 32 bits,
and compare `beq/bne/beqz/bnez` on `u(x)`. With the fix, all 31 real rows (my spec, which adds
the caller-excluded constants as positive controls) and all controls are unchanged, so no site here
depends on the defect. callconst.py has the mirror issue (unmasked `addi`), harmless here (all
constants 0..30) but it should mask too. Add `c94b.S` and `c94.S` (below) as the tools' controls.

## 5. PROOF-log-slot-B.md (9 sites): APPROVED, one text fix

rd.py (unmodified) reproduces logslot-rd.tsv byte for byte: all nine class B. By hand: every site is
a word load at +332 into a callee-saved register followed by its zero test, with the base the `g_osi_funcs_p` value just tested non-zero; offset 332 is
`_log_write` in the C3 layout of `wifi_osi_funcs_t` (the two ESP32-only fields are compiled out;
340 = `_log_timestamp`, the slot called first); in `esp_mesh_push_to_tcpip_queue` the base `s4` (0x128)
is redefined only at 0x246 and 0x30e, and both paths leave without coming back to a `g_osi_funcs_p`
reload. The default `g_wifi_osi_funcs._log_write = esp_log_write_wrapper` (esp32c3/esp_adapter.c:665).
Lifecycle: no deinit clearing applies (write-once; concurrent deinit out of domain, review 71).

**Text fix, point 2:** the claim that a NULL adapter makes the +332 load fault is wrong for these nine
sites. Each load is preceded by an explicit `beqz` on `g_osi_funcs_p` (the class-A site), so before
init the site is simply not reached. [P-abort-PMP] is not needed. The conclusion stands.

## 6. Mutation controls (`~/scratch/review-94/ctl/`, `mutations.txt`)

`c94.S` (assembled with `-mno-relax`, one `.text.<fn>` section per function) plus one mutant copy per
tool. Every mutant changes a control verdict:

| Mutant | Change | Caught by |
|---|---|---|
| A1 argtests | calls do not clobber caller-saved | `at_call` → arg-zero (wrong) |
| A2 argtests | joins overwrite instead of union | `at_join` origin set changes (verdict stays "other"; A1 is the verdict-level control) |
| C1 callconst | joins overwrite instead of union | `cc_join` 1\|2 → 2 |
| C2 callconst | calls do not clobber | `cc_clob` ? → 3 |
| P1 pathconst | joins keep the old state | `pc_join` loses an arm; `pc_loop` → site unreached |
| P2 pathconst | calls do not clobber | `pc_call` loses an arm |
| P3 pathconst | beq/bne swapped | `pc_prune`, `pc_reach`, `pc_loop` flip |
| rd.py (proof level) | `RD_SYM=g_log_level` | all 9 sites → OTHER |

The submission ships no mutation controls for argtests/callconst/pathconst/broadconst (the "controls" in
the README are output rows). Add `c94.S`/`c94b.S` with their expected rows.

## 7. Findings outside the 36 sites

**F2 (matters for the promotions).** `mesh_coding_ie_key` (2/3) and `ieee80211_init_mesh_assoc_ie` (4/5)
count 0x6 and 0xa as two-way. Both test the **a0** argument against zero, and no real caller can pass NULL:
- `esp_mesh_encrypt_vnd_ie`/`decrypt_vnd_ie`: a0 is copied from a3 at +0x14 and a3 is tested zero at +0x16 → exit; a0 is unchanged up to the call at +0x52.
- `ieee80211_mesh_quick_init`: `a0 = s0+2` at +0xa4, s0 the allocation result tested at +0x6e and used as the memset target at +0x76 (review 16 rule).

So the NULL arms (0x2e and 0x48) are witnessed only by cases `mesh_null_args.py` makes with a0 = NULL.
Screen (ii) admits them because `w5x_caller_args.json` gives a0 as `null` (non-constant = any value)
at those sites. These are out-of-domain witnesses, not in-domain coverage. Two consequences:
- If the coordinator wants these two bodies promoted, add 0x6 and 0xa to PROOF-guarded-args. I verified
  the facts above; they are the same argument as 0x8/0xc. Their literal branch coverage in domain is then
  1/3 and 3/5, not 2/3 and 4/5.
- Screen (ii) gap (general): a non-constant caller value admits NULL even where the caller has proven
  the pointer non-NULL. Other libmesh bodies on `mesh_null_args.py`'s list probably have the same
  over-count. A guardnn_pmp pass over those (body, parameter) pairs would size it. This is a coordinator
  item, not a defect of this submission.

**Minor.** In PROOF-constant-args P3', "at these seven sites" plus 0x1a0 is the README's 8; fine. The
caveat that a proof decides sites, not strength (pool ruling), is stated correctly in the README.

## Reproduce

    cd ~/scratch/review-94; . fn.sh
    python3 tools/census.py ar bodies.txt > census.txt          # caller census, 17 archives
    python3 -B $S/argtests.py mem/mesh sites.json               # S = evidence/c3-snowball-08/small-sweep
    (guardnn_pmp loop, as run.sh step 3) > my-guard.txt; python3 -B $S/callconst.py mem my-guard.txt
    python3 -B $S/pathconst.py mem/mesh spec.json; python3 -B $G/rd.py mem/mesh logslot.json my-rd.tsv
    cd ctl; (assemble c94.S/c94b.S into obj/ctl.a); run tools/, m_*/ and fix/ on at.json, cc.txt, pc.json, neg.json
