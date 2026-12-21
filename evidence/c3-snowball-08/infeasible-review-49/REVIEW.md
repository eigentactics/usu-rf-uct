<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 49: consumption-based libmesh label realization (R-A..R-H), under-realization direction

> Recorded copy: the reviewer's working files (scripts, disassembly, mutant trees) are not shipped. Its required changes are addressed in `../label-realize-r47/review-package.md` section 6.

Reviewer: independent re-review, 2026-12-20.

Inputs:
- Clone `reviewer/repo` at 738d82ea; `proofs/` is byte-identical to it.
- Baseline clone `reviewer/repo-main` at 72c2cd14.
- Follow-up clone `reviewer/repo811` at 811336a1.

Pools and calleeargs tables are review 47's; 430/430 pools match `pools-s3/calibration.json`. Env:
a Python venv with unicorn 2.1.4, ESP-IDF sourced, `PYTHONHASHSEED=0`.

I wrote `verdicts-before-package.txt` before reading `review-package.md`. The package changes none of those
verdicts, and every package number I checked I reproduced independently.

Every count below comes from my own runs of the verifier's code (`work/`):
- `new/`, `old/` and `n811/`: every case of all 560 bodies;
- `cf/` and `cf811/`: counterfactuals;
- `mut49*.json` and `mimpact/`: mutants.

## Verdicts

| Item | Verdict |
|---|---|
| R-A consumption (stub, global) | **FIXED** |
| R-B arity and returns | **FIXED** (table caveat, §1) |
| R-D reason order | **FIXED** |
| R-E twins | **FIXED**: 315 twins carry conditions; 0 realize |
| R-F byte-granular stack | **FIXED** (two unpinned guards, no current impact) |
| R-G find_expire 0/1 | **FIXED** |
| R-H tests | **PARTLY**: 22/22 tracked mutants killed, but my 18 new under-realization mutants: **9/18** |
| Under-realization (counterfactual) | **None that affects behaviour.** 74 substitutions differ, all in callee argument registers the callee never reads |
| uint32_t-return and unknown-callee limits | **Over-realize only**; they hide nothing |
| C Mutants A and B | **Both FAIL** (0 excused). They no longer discriminate in no-excuse mode (§5) |
| 379 raises | **Approve all** |
| Follow-up 811336a (ret_unused, unknown callees) | Safe in no-excuse mode; **the ret_unused table has real false entries** (§7) |

## 1. R-A..R-H, by trace

**Reproduction.** On the 520 accepted bodies:
- 535 newly unlabelled cases and 1 newly labelled;
- +379 two-way sites in 38 bodies (mesh_nwk_task_main +241), 0 lost;
- 9,159 unknown-callee calls.

These match `regrade-compare.json` exactly. Across all 560 bodies there are 616 newly unlabelled cases and +413
sites: the 40 infrastructure-failure bodies (fixture lacks both outcomes) add 81 cases and 34 sites. My labels
agree with `tools/regress.py`'s `beyond_domain_cases` on 12,303/12,303 cases. Retail observations and branch
outcomes are identical between HEAD and main for all 14,104 cases, so the R-G model change is behaviour-neutral.

**R-A FIXED.**
- `Session.on_stub` tags a0 only for an out-of-set delivery whose RA is inside the body; otherwise it realizes
  directly.
- `on_read` tags the loading instruction's rd.
- `finish()` realizes a stub or global condition only when its tag is in `used`. Log calls add no uses.
- The read hook's PC is exact: across all 560 bodies, 108,092 in-body arena reads all decode at the reported PC
  to a load whose base+imm and width match (`work/pccheck.py`; 0 mismatches).
- Mutant A's case (mesh_nwk_process_nvs_settings #19, esp_mesh_ap_list_clear's dead a0) is now unrealized.

**R-B FIXED.**
- At a call, only the callee's `mesh_live_args` registers are uses. An unknown callee counts as a0..a7.
- At `ret`: a0 for non-void bodies, () for void ones, and a1 only for 64-bit types.
- verify compares no return value for the 5 void bodies (`Machine.void`), so `returns_of` matches what is
  graded.
- candidate_monitor_timer_start #0 (Mutant B's site) is unrealized.
- **Caveat: two tables disagree.** The call-trace recorder (`recorded_args`, `ARITY`) compares registers that
  `mesh_live_args` says the callee never reads:
  - `esp_mesh_set_ie.constprop.0.isra.0`: live [], recorded 1;
  - `esp_mesh_find_conflict_root`: live [0], recorded 3.

  I confirmed both live sets in retail disassembly. So an out-of-domain value can sit in a graded observation
  while its condition is (correctly) unrealized. This is every counterfactual difference (§2), and it is
  behaviour-neutral.

**R-D FIXED.** `case_label` orders the label as static, then the code load, then the first realized reason.
Wiring tests pin it (RD1 is killed).

**R-E FIXED.** Twins carry `domain_twin` and their own conditions. 0 of 315 realize.

**R-F FIXED** (byte slots, partial reloads, aggregates at or above a stack address held in a live register).
Two guards are unpinned, but neither pattern occurs in libmesh today (0 impact):
- U1: a reload through a non-sp base;
- U7: first-byte-only provenance.

**R-G FIXED** (`ZERO_ONE_FINDERS`). `mesh_find_root_competitor` (exact set {0, 0x4008}) is still in the
generic pointer list. Its only conditioned body is esp_mesh_parent_select, which uses the vote feed and never
realizes it.

**R-H PARTLY.**
- Suites: test_label_realize 33/33, test_w5x_stub_domain 17 (2 skipped), test_image_load 10/10.
- Tracked suite: 22/22 mutants killed. I re-ran it recording the killing test: each is killed by a named test,
  and none by timeout.
- But 9 of my 18 new mutants survive the full suite, Integration and CandidateMutantsFail included (§5).

**64-bit stubs (latent).**
- `WIDE_STUBS` lists hal_get_tsf_time and __extendsfdf2 but omits `osi_slot_264` (`_esp_timer_get_time`). Its
  a1 is consumed at 104 libmesh call sites (`work/a1scan.py`).
- No stub condition names any 64-bit stub today: `w5x_stub_returns.json` has no exact set for them.
- `__moddi3`/`__divdi3` are real libgcc in the image, not stubs.

## 2. Under-realization: counterfactual substitution

Method (`work/r49b.py`): for every unrealized condition on every case (HEAD code), replace the out-of-domain
input and compare the outputs.

Replacements:
- **stubs:** at delivery time, by a code hook after the family and realize hooks, so only out-of-set deliveries
  change. Each of up to 4 in-set values is tried;
- **globals:** up to 4 writer values;
- **arguments:** the unused site's constants, plus a pure-use XOR perturbation.

Compared outputs:
- branch outcomes;
- executed PCs;
- return;
- the non-log call trace;
- the arena, with substituted bytes masked;
- the log-only trace.

| Scope | Substitutions with an actual change | Identical | Differ |
|---|---|---|---|
| All unrealized conditions (6,868 cases) | 3,660 | 3,586 | 74 |
| Newly unlabelled, all 616 cases (all covered) | 1,682 | 1,635 | 47 |
| Newly unlabelled, accepted bodies (535) | 1,513 | 1,469 | 44 |

51,782 further stub substitutions had no out-of-set delivery to replace, so they are trivially identical.

**All 74 differences are call-trace entries in registers the callee does not read:**
- 58 at `esp_mesh_set_ie.constprop.0.isra.0`. The callee calls `esp_mesh_ie_update_rssi` (which builds its own
  buffer at sp+4) and then tail-calls `esp_wifi_vnd_mesh_set(g_mesh_ie, g_mesh_chain)`. It reads no argument
  register. The stub result left in a0 (mesh_nwk_manual_networking, esp_mesh_clear_parent.part.0,
  mesh_parent_select_done, mesh_process_root_candidate) is recorded because ARITY=1.
- 16 at `esp_mesh_find_conflict_root`'s a1. The callee reads only a0. These come from
  mesh_is_new_found_conflict_root's out-of-domain a2.

Rerun with argument positions masked to each callee's live set (`work/r49c.py`): **0 differences** in those 5
bodies. There are 0 differences in branch outcomes, PCs, return, arena or any live argument. Global
substitutions gave 704/704 identical, so no fixture model reads a screened global behind the hook.

Specific paths checked (by trace and by mutant):
- **A stored value reloaded through another base.** Address-based, so correct. U1 shows no current case depends
  on it.
- **A value passed to a callee that uses it.** The live table is applied. Two blind spots in `mesh_live_args.py`:
  - an argument used only by an indirect or out-of-archive call counts as dead;
  - a value passed straight back is dead.

  These can matter for branch evidence only if a stub *model* reads or returns the argument. The counterfactual
  shows none.
- **Arithmetic into a branch.** Every ALU op is a use (U2 and U3 are killed).
- **Partial width.** Byte slots. U7 survives with 0 impact.
- **a1 of 64-bit stubs.** Above: latent.
- **Mixed log/control use.** HEAD is right: a value logged from an s-register and later branched on is still
  tracked. But **U4 (a log call ends tracking) survives every test and would unlabel 14 real cases**
  (mesh_node_process_cycle, esp_mesh_pack_multi_routing_table).
- **Log classification.** `osi_slot_332` really is `_log_write`: retail NULL-checks +332, calls +340
  (`_log_timestamp`), then calls the +332 pointer with the format.

## 3. Spot-checks of gained sites

10 sites, chosen with seed 49; 7 are in mesh_nwk_task_main (`work/spot10.json`). The "contributors" are the
newly unlabelled cases that supply the site's new outcome.

| Site | Contributors | Counterfactual over their conditions | Hand trace |
|---|---|---|---|
| mesh_nwk_task_main +0x12fe | 11 | 20 identical | `mesh_nwk_process_ie_change`/`mesh_adjust_passive_scan_time` results: `jal +0x26a`, a0 overwritten at +0x110 unread |
| mesh_nwk_task_main +0x1d94 | 14 | 87 identical | handler results discarded; `lookup_route` result overwritten by `_log_timestamp` (reads nothing) |
| mesh_nwk_task_main +0x1f96 | 10 | 83 identical | `send_stop_vote`/`recv_release` results overwritten unread |
| mesh_nwk_task_main +0xfaa | 14 | 123 identical | `check_layer` result overwritten by `esp_timer_get_time` (reads nothing); `route_announce_timer_stop` reads nothing |
| mesh_nwk_task_main +0x1c6a | 5 | 37 identical | `set_root_candidate_ie` results overwritten unread |
| mesh_nwk_task_main +0xa52 | 16 | 55 identical | `flush_scan_result` result dead |
| mesh_nwk_task_main +0x4f6 | 9 | 63 identical | `child_clr_ps_duty`/`process_child_event`/`ie_update_capacity` results dead |
| mesh_nwk_manual_networking +0x66 | 5 | 5 identical, 5 dead-arg only | site is `bne a3,1` on `lbu 0(a0)` (the argument struct); stub results come later and are dead or reach only the reads-nothing callee |
| esp_mesh_send_block_deinit +0x1c | 3 | 6 identical | `free_context` result overwritten at +0x5c; no out-of-set global read |
| mesh_recv +0x1f2 | 1 | 2 identical | `free_context` result dead |

**10/10 are in domain on every consumed dimension.** The mesh_nwk_task_main dispatch loop discards every
handler's return value; this is the whole source of its +241.

## 4. The uint32_t-return and unknown-callee limits

**Over-realization only.** Counting a0 at every return can only add a use. A label only drops a case's outcomes,
so it cannot add evidence.

**Unknown callees.** The fallback counts a0..a7, plus the R-F aggregate, at the call. Caller-saved provenance is
then dropped; that is ABI-correct, and anything the callee could return was already counted as used.

**Image-local callees.** I resolved all 61 image-local targets against each image's symbol table. They are real
libc code linked into the image, and all take three or fewer arguments, so the fallback over-counts:
- `memset`, `memcmp` and `memcpy` have `mesh_live_args` records but are looked up by fixture address only;
- `strnlen` has no record.

Of the 8,981 calls at 811, 8,009 are in `_mesh_roots_process_gone`, which calls memset, memcmp and memcpy.
These helpers run outside the body, so their stub calls and arena reads realize directly. A stack source they
read is covered by R-F. Nothing is dropped.

## 5. Mutants

**Tracked suite:** 22/22 killed (`work/mut-tracked.json`).

**Review 47's C mutants:** both are rejected with 0 excused mismatches.
- Mutant A (list-clear deleted) fails at case 19 on the band callback trace (`work/rcA/`).
- Mutant B (`return 0x5a5a`) fails at case 0 on the return (`work/rcB/`).
- Note: in no-excuse mode they would fail on main too, so they no longer test R-A/R-B. What tests R-A/R-B is
  that those cases are now unlabelled, and that the counterfactual finds no behavioural use.

**New under-realization mutants** (`work/mutants49.py`, run by `work/run_mutants49.py` in hard-linked trees).
"Caught" means a test of the three suites fails. Impact is the effect on the real 560-body regrade
(`work/mimpact/`, `work/impan.py`).

| | Mutant | Caught | Impact if shipped |
|---|---|---|---|
| U1 | stack reload keeps provenance only through sp | **no** | 0 |
| U2 | ALU ops are not uses | yes | |
| U3 | branches are not uses | yes | |
| U4 | a log call ends tracking of every value | **no** | **14 cases unlabelled** (2 bodies) |
| U5 | WIDE_STUBS = () | **no** | 0 |
| U6 | calls drop callee-saved (s0..s11) provenance too | **no** | **114 cases, +35 false sites, 25 bodies** |
| U7 | partial reload takes only its first byte | **no** | 0 |
| U8 | R-F aggregate only exactly at the passed address | yes | |
| U9 | unknown callee reads nothing | yes | |
| U10 | non-void return is not a use | yes | |
| U11 | global loaded outside the body not realized directly | **no** | 0 |
| U12 | stub returning outside the body not realized directly | yes | |
| U13 | stub result tagged in a1 | yes | |
| U14 | copy drops provenance | yes | |
| U15 | live-args table off by one register (verify glue) | **no** | **70 cases unlabelled, 13 labelled, +1 site** |
| U16 | step hook covers only the first half of the body | **no** | **388 cases, +109 false sites, 67 bodies** |
| U17 | arena store of a tagged value is not a use | yes | |
| U18 | a narrower load of a global is not tagged | **no** | 0 |

**Catch rate: 9/18.** Uncaught: U1, U4, U5, U6, U7, U11, U15, U16, U18. Four of them (U4, U6, U15, U16) would
silently add out-of-domain evidence today.

## 6. Recommendation on the 379 raises

**Approve all 379** in no-excuse mode.
- Every gained site rests on cases whose out-of-domain inputs are unconsumed.
- The counterfactual shows no behavioural use across all 616 newly unlabelled cases. The only differences are
  dead registers in the call trace.
- 10/10 spot-checks hold.

The test gaps (U4, U6, U15, U16) are about future regressions, not today's labels: HEAD's behaviour on those
paths is correct, as the mutants' impact against HEAD shows.

## 7. Follow-up 811336a: `mesh_ret_unused.json` and unknown callees

**Effect.** 811 unlabels 84 more cases (61 in accepted bodies) and adds +25 sites in 4 bodies:
mesh_nwk_task_main 12, mesh_tx_task_deinit 7, mesh_connect_to_candidate 3, esp_mesh_tx_task_deinit 3. Branch
outcomes are unchanged from HEAD. 351 retail observations change; those are call-trace recordings, because of
the live-table update. **Counterfactual on the 84 cases** (`work/cf811/`): 294 identical and 73 different; 0 differ in branch outcomes or PCs.
- 23 are the known dead register at `esp_mesh_set_ie.constprop.0.isra.0`.
- **50 differ in the graded return value**, in 4 bodies 811 newly lists as ret_unused: mesh_tx_task_deinit,
  esp_mesh_tx_task_deinit, _mesh_set_flag_roots_found and mesh_bcn_change_timer_start. The out-of-domain
  value (a stub result, or an argument) is returned, and verify still compares the return (catalog
  `uint32_t`).
- The +25 sites are therefore still in-domain-equivalent. But 811 is the first change that puts an
  out-of-domain value into a graded *output* of an unlabelled case.
- 3 of those 4 bodies are entries the conservative regeneration drops (below). Only mesh_bcn_change_timer_start
  survives it.

**Safety in no-excuse mode.** A value whose only use is the return never steers a branch in the body. So dropping
"a0 at ret" cannot create out-of-domain branch evidence, even where the table is wrong.

**The table itself is not sound.** The generator inherits `mesh_live_args`' dataflow:
- returns read nothing, so a caller's call → epilogue → `ret` is treated as discarding the callee's result;
- indirect and out-of-archive calls read nothing.

I regenerated it with those two gaps closed. The published generator reproduces the 811 file exactly (803
entries; 202 among the 560 bodies). The variant drops 241 entries, 59 of them among the 560.

Confirmed false entries, in retail disassembly:
- `esp_mesh_set_parent_candidate_config`: `esp_mesh_parent_select` +0x1ae calls it, then `c.j .L2946`, restores
  registers, and `c.jr ra` with a0 intact, i.e. `return esp_mesh_set_parent_candidate_config(x)`.
  esp_mesh_parent_select is not in the list.
- `esp_mesh_tx_tid_flush`: `esp_mesh_wifi_recv_cb` +0x462, then `c.j .L32`, epilogue, `c.jr ra`.
  `esp_mesh_wifi_recv_cb` is a registered callback whose result the driver reads.
- Same pattern for `mesh_mutex_unlock` (through `mesh_tx_cb`), `esp_mesh_quick_funcs_init` (through
  `mesh_init_cb`) and `mesh_free` (through the timer callbacks).

**Missed indirect callers.**
- Every other prebuilt ESP-IDF `.a` for esp32c3 (30 libraries): `nm -u` finds no reference to any listed name.
- Callback registration through an argument still needs an address relocation, which the generator excludes.
- `.ld` files are not scanned. The esp32c3 ROM scripts name 9 listed **libpp** functions (lmac*, mac_tx_set_*),
  none of them libmesh.
- Jump tables: the generator models a switch `jr` as a tail call with no successors (29 functions, including
  mesh_nwk_task_main). Giving those dispatches their real table successors changes one live entry,
  `wifi_nvs_set` (a1; not a libmesh callee), and no ret_unused entry.

**Spot-check of 5 entries that survive the conservative variant** (seed 49): esp_mesh_ap_list_clear_expire,
mesh_nwk_process_child_event, mesh_print_txQ_waiting, esp_mesh_ie_init, mesh_nwk_duty_clr_master_identity.
- 11 call sites in all.
- 6 overwrite a0 in straight line before any read (`c.li a0,0`, `c.addi4spn a0`, …).
- 5 branch first. For those I rely on the conservative dataflow, which also finds a0 dead.

These hold.

**Unknown callees at 811 (8,981).** Over-only, as in §4.

## Required changes

1. Tests that kill U6, U16, U15 and U4 (each has real impact), and U1, U5, U7, U11, U18. In particular:
   - a fact for a value kept in an s-register across a call;
   - a Unicorn glue test that the step hook covers the whole body;
   - a glue test of the address→live-args mapping;
   - a log-then-branch fact.
2. Make `recorded_args`/ARITY agree with `mesh_live_args`, or count recorded registers as uses. Today graded
   observations include dead registers (esp_mesh_set_ie.constprop.0.isra.0, esp_mesh_find_conflict_root).
3. Derive `WIDE_STUBS` from an a1-consumption scan (add `osi_slot_264`), before any 64-bit stub gets a condition.
4. Fix `mesh_ret_unused.json` before any excuse mode (R-C):
   - a return must count as using a0;
   - an indirect or unknown call must count as reading a0..a7, or use the osi slot arity;
   - scan `.ld` files for outside callers;
   - give jump tables their successors.

   Drop at least esp_mesh_set_parent_candidate_config and esp_mesh_tx_tid_flush now.

   Either stop comparing the return of a ret_unused body, or keep a0 as a use while it is compared. Today 811
   grades out-of-domain returns as in-domain evidence (4 bodies, 50 substitutions). The +25 sites at 811 are
   in domain: approve them with item 4, or after it.
5. Resolve image-local callees by the image symbol table (memset, memcmp, memcpy → LIBC records; add `strnlen`: 2).
6. `mesh_live_args.py`: the same two dataflow blind spots also affect argument live sets (and so screen-(ii)
   sites). Fix them together with item 4.

## Peer-reachable retail issues

None found. This review touched emulator labelling and grading only.

## Reproduce

The reviewer's scripts (`work/`) and its disassembly are not shipped.
