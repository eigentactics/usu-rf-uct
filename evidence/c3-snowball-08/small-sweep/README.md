<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Small Wi-Fi archives: post-audit sweep of the partial bodies' one-way sites (small-sweep, 2026-12-22)

**Question.** After audit A-1222 and the 2026-12-22 rulings, which one-way sites of the `partial`
entries of `libmesh.a`, `libespnow.a`, `libwapi.a` and `libcore.a` can close now, and what blocks
each of the others? This is the libpp/libphy sweep method ([../libpp/sweep2/](../libpp/sweep2/README.md))
applied to the small Wi-Fi archives.

**Scope.** At main f3b588a7:
- `libwapi.a` and `libcore.a` have no `partial` entry.
- `libespnow.a` has three, and all carry a `strength_hold` (`mt_get_peer_info` and `mt_send_cb`
  belong to other lanes; `mt_set_lmk` waits on its A-1222 fix). They are not touched.
- `libmesh.a` has 392. Of these, 197 carry a `strength_hold` (181 and 5 wait on the search-pool screen,
  9 on A-1222 fixes, 2 on pending proofs) and are left alone. None of the other 195 is on the claims-audit or
  n80-triage held lists (the build checks the first; both stay untracked); the coordinator should say
  if any libmesh site is held privately. The 195 were graded; 8 of them have a terminal no-c3-caller
  disposition.

**Inputs.**
- Grading: `tools/regress.py --keys` with `--case-edges` on a build host (nice 15, `ulimit -v` 12 GB,
  `oom_score_adj` 1000) with the mesh search pools and generated tables of audit A-1222, at f3b588a7:
  195/195 accepted. The same tree without the searched pools for the two-tree check (below), and
  `mesh_add_invalid_rc` again at da474832 with and without the pools.
  `tools/partial_classes.py` gives the class letters.
- Approvals: `tools/infeasible_sites.json`. Rulings through COORDINATOR-NOTES 2026-12-22: the
  @param and function-pointer-field contracts (review 76, espnow-res), vendor-IE callbacks, the vprintf
  hook va_list ruling (pt-getie), init/deinit lifecycle (a1222-n80, review 71), private headers
  (pt-stack), [P-abort-PMP] (review 70), review 78's guarded-args rule and review 84's classes F/B.

## Ledger: one entry partial -> strong; 29 more held by the searched pools

The regrade showed 30 graded bodies with **no unapproved one-way site**: every site is two-way through
in-domain cases, or (8 bodies) every remaining one-way site is already in `tools/infeasible_sites.json`.
They grade partial only because `oracle/rv32/verify.py`'s `assert_hangs` table still lists sites that
the review-49 regrade (2026-12-20) made two-way, and the tier-1 strength audit refuses `strong` while an
exemption site is unproven (their ledger notes: "the approved partial -> strong raise is held").

**The two-tree check.** The 2026-12-19 ruling demoted 181 strong libmesh bodies whose counted arms are
reached only by the searched (unpublished) mesh pools, to be restored only after pool pinning plus the
libmesh domain screen. These 30 were partial then, so that audit did not look at them. The same
regrade of the 30 at f3b588a7 in a tree without the searched pools (only the tracked
`oracle/rv32/mesh_cases` files) gives:
- 29 bodies lose counted arms: 23 fail outright (the fixture lacks both outcomes of sites the pools
  reach) and 6 grade with fewer two-way sites (for example `mesh_select_is_better_parent` 16/16 -> 6/16,
  `esp_mesh_copy_mgmt_announce` 10/24 -> 2/24).
- `mesh_add_invalid_rc` keeps 2/8 both ways: its two two-way sites are reached without the pools, and
  its other six sites are approved.

So only `mesh_add_invalid_rc` is promoted:
- Its `assert_hangs` line drops the stale site 0xa0 (two-way in domain). `case_exemptions.py` would also
  drop the approved 0x28 and 0xca, which labelled pool cases complete; they are kept by hand so the body
  still grades without the searched pools. 0x2e and 0xd0 (NULL `_log_write` tests, approved) stay.
- Regrade at da474832 (accepted with and without the pools: 2/8 both ways in each),
  `tools/grade_reproduce.py --write` for its receipt, then `tools/ledger_sync.py --without-evidence
  --apply`: partial -> strong, `infeasible_sites` filled (0x16, 0x28, 0x2e, 0xbe, 0xca, 0xd0), branch
  coverage unchanged (2/8). README recount: libmesh 112 strong, 378 partial.

The other 29 are left partial, with their stale exemption lines, under the 2026-12-19 ruling; census.json
lists them under `no_unapproved_site`. **For the coordinator:** they need the same restore path as the
181 (pool pinning plus the domain screen), and probably the same `strength_hold` text, so that a later
exemption trim and `ledger_sync` does not promote them by accident. **Done** (coordinator ruling,
2026-12-22): all 29 carry that `strength_hold`. They are `_mesh_remove_gone`,
`esp_mesh_ap_list_clear_invalid`, `esp_mesh_check_multi_redundant_ack`,
`esp_mesh_combine_multi_redundant_ack`, `esp_mesh_copy_mgmt_announce`, `esp_mesh_free_context`,
`esp_mesh_get_root_addr`, `esp_mesh_ie_update_capacity`, `esp_mesh_parse_beacon`,
`esp_mesh_pm_rx_beacon_process`, `esp_mesh_pm_tbtt_timeout_process`, `esp_mesh_remove_conflict_root`,
`ieee80211_add_mesh_duty_signaling`, `ieee80211_add_mesh_ext_assoc_ie`, `ieee80211_add_mesh_ps_ie`,
`ieee80211_add_mesh_ssid_ie`, `ieee80211_is_mesh_roots_announce`, `ieee80211_is_mesh_roots_fixed`,
`ieee80211_is_mesh_roots_gone`, `mesh_add_option`, `mesh_nwk_process_leaf`, `mesh_post_parent_assoc_ie`,
`mesh_post_parent_switch_candidate`, `mesh_ps_control_set_sleep`, `mesh_ps_set_new_duty`,
`mesh_select_is_better_parent`, `mesh_select_parent_compute_rank`, `mesh_update_rcandidate_rssi`,
`print_roots_ie`.

## Review 94: all proof sites approved; three more strong

Review 94 ([REVIEW-94.md](REVIEW-94.md)) approved all 36 sites and accepted class P, with a tool fix and
a text fix. Applied:
- **38 entries in `tools/infeasible_sites.json`** (reviewer "independent Claude reviewer
  (coordinator-run), infeasible-review-94, 2026-12-22"): the 36, plus `mesh_coding_ie_key` 0x6 and
  `ieee80211_init_mesh_assoc_ie` 0xa under the coordinator's ruling on the review's finding F2. Those two
  sites test a0, which no real caller passes NULL; their NULL arms had been counted two-way through
  `mesh_null_args.py` cases with a0 = NULL. A `nonnull` rule for a0 of both bodies in
  `oracle/rv32/w5x_msg_fields.json` now labels those cases beyond domain, so the bodies count only their
  in-domain arms: 2/3 -> 1/3 and 4/5 -> 3/5. `scan_result_print` 0x1a0 is recorded as "site unreachable"
  (both arms).
- **Tool fix:** pathconst.py masks `li` values and the entry constant to 32 bits and compares equality
  unsigned; callconst.py masks `li` and `addi`. The reviewer's controls `controls/c94.S` and
  `controls/c94b.S` and eight mutants run under [controls/controls.py](controls/controls.py) (needs the
  RISC-V binutils): the real tools give the expected rows and every mutant is caught. The regenerated
  outputs are unchanged by the fix.
- **Text fix:** PROOF-log-slot-B.md point 2 (the site is not reached with a NULL adapter: an explicit test
  comes first; [P-abort-PMP] is not needed).
- **Regrade** of the 195 at eca53889 (195/195 accepted; only the two F2 bodies changed), then
  `ieee80211_init_mesh_assoc_ie`'s stale `assert_hangs` line (0x30, 0x54, two-way with and without the
  pools) was dropped and the three bodies below regraded at bc4cfe5f.
- **`ledger_sync`:** `esp_mesh_send_root_switch` (1/2), `ieee80211_init_mesh_assoc_ie` (3/5) and
  `mesh_coding_ie_key` (1/3) partial -> strong, receipts re-recorded at bc4cfe5f. Their two-way arms do
  not need the searched pools (two-tree check). `esp_mesh_ap_list_find_invalid` would also sync strong
  (its last site 0x78 is approved) but fails without the pools, so it got the same pool-ruling
  `strength_hold` as the 29 and stays partial. README recount: libmesh 115 strong, 375 partial.

## Hand cases for the 19 case-debt sites (mesh-cases, 2026-12-22)

The 19 case-debt sites (13 bodies, below) now have in-domain hand cases in
`oracle/rv32/mesh_ret_cases/<body>.json` (generator "hand (mesh-cases, 2026-12-22)"). Each case starts
from one of the twelve generic base cases (no searched pool) and sets a coherent per-body state by hand:
an arena diff plus, where needed, callee scripts (`ret_by_cb`). Each names the arm it was written for
(`credited`) and its in-domain reasons (`domain`): the real call site whose arguments it uses
(`w5x_caller_args.json`), the writer that leaves each global or field value (`g_log_level` 3 and the
adapter installed after `esp_wifi_init`, `g_is_mesh_started` 1 from `esp_mesh_start`, ...), and callee
results inside their sets. Census fields get no twins, so no case relies on one. The cases run after
every other libmesh case, through the libmesh screens (i)-(iii); `tools/test_mesh_board_cases.py` checks
the "hand" kind.

Regrade of the 13 bodies at 49a53809 in two trees, with the searched mesh pools and with only the
tracked `oracle/rv32/mesh_cases` files ([hand-cases.json](hand-cases.json) lists, per credited arm, the
unlabelled cases that reach it in each tree):
- **Every credited arm is reached by an unlabelled hand case in both trees.**
- **Closed, 10 sites (7 bodies):** two-way in domain now: `_mesh_check_window_close_expire` 0xc2,
  `_mesh_reset_window_open_time` 0x76, `candidate_monitor_timer_start` 0x46, 0x4c and 0x160,
  `esp_mesh_ap_list_find` 0x26, `esp_mesh_send_xon` 0x17a, `mesh_set_self_organized` 0xf8,
  `mesh_update_route_table` 0xa2 and 0x1ea (`closed_by_hand_cases` in census.json).
- **Witnessed, 9 sites (7 bodies):** the in-domain arm now has a witness and the other arm stays
  excluded: eight NULL tests of arguments every caller passes non-NULL and `esp_mesh_send_xon` 0xf0
  (caller constants). They are claimed in [PROOF-mesh-cases.md](PROOF-mesh-cases.md), which review 97
  ([REVIEW-97.md](REVIEW-97.md)) approved for all 9 sites; they are in `tools/infeasible_sites.json`
  (census class "approved (review 97)"). The review's two text fixes are applied (the a1 = base + 3
  wording in the proof, and the domain sentence of `mesh_process_mgmt_routing_table` case 0, whose
  bytes are unchanged). No body is promoted: each keeps analysis debt, and the pool hold stays.
- **Other sites:** the cases also make 11 other sites two-way in domain with the pools (for example
  `mesh_update_route_table` 0x11c and 0x238, `mesh_set_self_organized` 0xac and 0x104); none is lost.
  With the pools all 13 bodies grade accepted, and their regraded branch coverage is
  `regraded_branch_coverage` in census.json.
- **Without the pools** 12 of the 13 bodies still fail outright (the fixture lacks both outcomes of
  other sites that only the pools reach), so the 2026-12-19 pool ruling keeps their ledger entries as
  they were. `esp_mesh_ap_list_find` grades 5/11 both ways in both trees (one more hand case reaches
  0x24's other arm), so `tools/ledger_sync.py` raised its branch coverage 4/11 -> 5/11 (still
  partial: analysis debt).

Clock ruling (coordinator, 2026-12-22): `_mesh_check_window_close_expire` 0x70 and 0x7c are two-way
with the pools only through their 0x166 arm, which needs `_esp_timer_get_time` to read earlier than the
stored open time (an earlier reading of the same clock). `_esp_timer_get_time` is monotonic, so those
pool cases are out of domain and the arms do not count (census.json `pool_notes`). After review 97 its
only other one-way site, 0x2, is approved (review 94) and 0xc2 is two-way, so `tools/ledger_sync.py`
would have raised it to strong on the pooled regrade; it got the pool-ruling `strength_hold` instead,
like the 29 (it fails without the pools).

The same ruling applies to `oracle/rv32/mesh_ret_cases/esp_mesh_ie_monitor.json` (a scripted case from
tools/mesh_ret_search.py, found by review 97). Its clock reads 2^32 + 4096 µs and then 4096 µs, so it runs
backwards after the first read, and nothing it reaches after the second read counts. Its credited arm
0xbc->0xc2 is decided on the first read and stands. Check: in the regrade with the pools the case records
no branch outcome after 0xbc->0xc2. Without the case the body fails (0xbc one-way); with it the body is
3/6, as in the ledger. So no counted arm rests on the backwards read (census.json `clock_notes`).

## The census: 1,175 one-way sites in 165 bodies (as submitted), 1,172 after review 94, 1,151 after the hand cases

[census.json](census.json) (regenerated after review 94 from the receipts at eca53889) lists every site
still in a partial body with its regress class letter, the outcomes reached, the
labelled outcomes and label families, its class and a note. [build_census.py](build_census.py)
regenerates it and fails on any table site that is not an unapproved one-way site, on a closed site
that is not two-way in domain, on a held name, and on any receipt whose branch coverage differs from the
ledger's (for the 13 hand-case bodies: falls below it). After mesh-cases, census.json is built from
the eca53889 receipts with the 13 hand-case bodies' receipts from the 49a53809 regrade (the other 152
bodies' rows are identical to the review-94 census); case debt 19 -> 0 (10 closed, 9 approved by
review 97), analysis debt 1,113 -> 1,102.

| Class | Sites | Bodies | What it means here |
|---|---:|---:|---|
| guarded-args (review 78) | 14 | 12 | [PROOF-guarded-args.md](PROOF-guarded-args.md): approved (review 94) |
| constant-args (review 84 class F) | 5 | 4 | [PROOF-constant-args.md](PROOF-constant-args.md): approved (review 94) |
| constant-args (path lemma) | 8 | 8 | the same proof, class P (new lemma): approved (review 94) |
| log-slot class B (review 02 rule) | 9 | 4 | [PROOF-log-slot-B.md](PROOF-log-slot-B.md): approved (review 94) |
| case debt | 19 | 13 | below (now 0: the hand cases above) |
| domain-excluded (ruling) | 7 | 3 | `mesh_select_parent_limit_layer2_cap`, `mesh_select_parent_try_layer`, `esp_mesh_process_ps_awake`: terminal no-c3-caller |
| analysis debt | 1,113 | 157 | below (1,102 after the hand cases) |

After the hand cases: guarded-args (mesh-cases addendum), 8 sites in 7 bodies, and constant-args (path
lemma, mesh-cases addendum), 1 site, both in [PROOF-mesh-cases.md](PROOF-mesh-cases.md). The path-lemma row
was re-checked with the review-94-fixed pathconst.py and is unchanged. Review 97 approved all 9, and
census.json lists them as "approved (review 97)".

The table is the classification as submitted (36 proof sites). In the regenerated census.json the 33
approved sites still in partial bodies have class "approved (review 94)" with the proof class in the
note; the five in the three bodies now strong (`esp_mesh_send_root_switch` 0x7c, `mesh_coding_ie_key`
0x6/0x8, `ieee80211_init_mesh_assoc_ie` 0xa/0xc) leave the census with their bodies.

### How the proof classes were found

1. [argtests.py](argtests.py) classifies every site by what it tests: the register origins from the
   body's entry (a forward may-analysis; `mv` keeps the origin, any other write or call destroys it).
   64 sites are zero tests of an unmodified argument, 42 compare one with another value, 1,068 test
   something else, and one (`mesh_ps_control_timeout_process` 0x168) is in a body with an indirect jump and no table, which argtests.py does not analyse ([argtests.out](argtests.out)).
2. For those 106 sites, `guardnn_pmp.py --callers` (sweep2, approved) lists every call site of the body
   in the 17 archives with its non-NULL verdict ([guard-rows.txt](guard-rows.txt)).
   [callconst.py](callconst.py) gives the value set of the argument register at each call site
   ([callconst.out](callconst.out)), and [pathconst.py](pathconst.py) walks the body once per caller
   constant to find the arms it can reach ([pathconst.out](pathconst.out)).
3. Public bodies (in `esp_mesh.h`: `esp_mesh_send`, `esp_mesh_recv_toDS`, `esp_mesh_get_rx_pending`,
   `esp_mesh_get_ie_crypto_key`, `esp_mesh_available_txupQ_num`) are left out: an app may pass any
   value the API documents.
4. [broadconst.py](broadconst.py) runs the same walk for every analysis-debt site of every non-public
   body whose call sites all pass a constant in some argument register ([broadconst.out](broadconst.out)).
   It found one more site, `scan_result_print` 0x1a0, which no caller constant reaches (class P); its
   output also lists the class-P sites still in partial bodies, as a consistency check.
5. The nine class-c sites (the `_log_write` NULL test) that `tools/infeasible_sites.json` does not
   hold were checked with review 05's rd.py ([logslot-rd.tsv](logslot-rd.tsv)).

### Case debt (19 sites, 13 bodies; all addressed by the hand cases above)

The missing arm looks reachable in domain, but no in-domain case reaches it:
- **A caller constant reaches it** in pathconst's walk (an over-approximation: a candidate path, not a
  witness): `_mesh_check_window_close_expire` 0xc2, `_mesh_reset_window_open_time` 0x76,
  `esp_mesh_ap_list_find` 0x26, `esp_mesh_send_xon` 0x17a, `mesh_update_route_table` 0xa2 and 0x1ea,
  `candidate_monitor_timer_start` 0x46, 0x4c and 0x160, `mesh_set_self_organized` 0xf8.
- **The excluded arm is excluded, but no in-domain case reaches the site**, so the other arm has no
  witness: `esp_mesh_send_xon` 0xf0 (constants), and the zero tests whose callers all pass non-NULL,
  `esp_mesh_best_effort_tx` 0x122, `esp_mesh_delivery_toDS` 0x6a, `esp_mesh_forward_packet` 0x8e,
  `esp_mesh_recv_xon` 0x68, `esp_mesh_send_mgmt` 0x90, `esp_mesh_send_xon` 0x90,
  `mesh_process_mgmt_routing_table` 0x88 and 0x264.

No case was added in this pass. The arms are reached today only by cases the screen labels, and the
wave50/wave51 generators give libmesh census fields no twins (`targets._w5x_stub_domain`: writers set
fields together), so an in-domain witness needs a hand case with a coherent state per body (for
example, `_mesh_check_window_close_expire` 0xc2 needs the window-table entry for index 0 set, which the
a0 = 0 cases leave clear). `_mesh_check_window_close_expire` is the one body where that case and the
class-F proof would together make it strong.

### Analysis debt (1,102 sites, 157 bodies; 135 bodies have nothing else)

Figures after the hand cases (before: 1,113 sites; b 524, n 383, u 206; 131 bodies with nothing else).
By regress class letter:
- **b, 513 sites:** the other arm was reached only by labelled cases. Label families over these
  sites: a callee result outside its set (206), `g_is_mesh_started` with no in-domain writer's value
  (134), `g_log_level` other than 3 after init (109), arguments no real call site passes (35), the
  image-load screen (24), other state globals (`g_is_standalone_sta`, `g_mesh_topology`,
  `g_is_mesh_inited`, `g_mesh_ext_cfg`, `s_is_parent_set`, connect/disconnect flags; 61), a NULL
  adapter (2). A site counts once per family its labels name. Closing these needs coherent-state
  in-domain cases (no twins for census fields), or a proof that the arm needs the labelled condition.
  The `g_is_mesh_started` family (the largest state-global one) would most likely be closed by a
  generator that sets the mesh-started state consistently with its writers (`esp_mesh_start`), which
  is a generator change for a ruling, not done here.
- **n, 378 sites:** no in-domain case executes the site.
- **u, 211 sites:** every case takes the same arm; not analysed site by site in this pass.

## Files

| File | What |
|---|---|
| [census.json](census.json), [build_census.py](build_census.py) | the census and its generator |
| [PROOF-guarded-args.md](PROOF-guarded-args.md), [PROOF-constant-args.md](PROOF-constant-args.md), [PROOF-log-slot-B.md](PROOF-log-slot-B.md) | 36 sites for independent review |
| [PROOF-mesh-cases.md](PROOF-mesh-cases.md), [REVIEW-97.md](REVIEW-97.md) | 9 sites whose other arm the hand cases witness; approved by review 97 (paraphrased verdict) |
| [hand-cases.json](hand-cases.json) | per credited arm of every hand case: the unlabelled cases reaching it with and without the searched pools |
| [run.sh](run.sh) | regenerates the screen outputs below |
| [argtests.py](argtests.py), [argtests.out](argtests.out) | site shapes (register origins) |
| [guard-rows.txt](guard-rows.txt) | `guardnn_pmp.py --callers` rows for every argument-test site |
| [callconst.py](callconst.py), [callconst.out](callconst.out) | argument values at the call sites |
| [pathconst.py](pathconst.py), [pathconst.out](pathconst.out) | arms reached per caller constant |
| [logslot-rd.tsv](logslot-rd.tsv) | review 05 rd.py over the nine log-slot sites (no instruction column) |
| [broadconst.py](broadconst.py), [broadconst.out](broadconst.out) | the class-P walk over every analysis-debt site of a body whose callers all pass constants |
| [REVIEW-94.md](REVIEW-94.md) | the review (retail instructions paraphrased) |
| [controls/](controls/) | the reviewer's c94.S/c94b.S controls; controls.py runs them and the eight tool mutants |

## Commands

    # KEYS: the 195 libmesh.a partial keys at f3b588a7 without strength_hold (build host with ESP-IDF
    # v6.1.1, the mesh search pools and the generated tables of oracle/README.md)
    python3 -B tools/regress.py --keys KEYS -j 6 --receipts RC --case-edges CE --report R.json      # tree f3b588a7
    # two-tree check: the same tree with oracle/rv32/mesh_cases holding only its tracked files
    python3 -B tools/regress.py --keys KEYS30 -j 6 --receipts RCNP --report RNP.json
    # mesh_add_invalid_rc: trim (case_exemptions.py on its receipt alone; 0x28/0xca kept by hand), regrade
    # at da474832 with and without the pools, then
    python3 -B tools/grade_reproduce.py R1.json --raw-receipts RC1 --commit da474832... --out S.json --date 2026-12-22 --write
    python3 -B tools/ledger_sync.py --without-evidence --apply R1.json
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B evidence/c3-snowball-08/small-sweep/build_census.py PC.json RC local/embargo/claims-audit-held-names.json > census.json
    bash evidence/c3-snowball-08/small-sweep/run.sh RC OUT    # screen outputs (about 20 minutes)
    python3 -B evidence/c3-snowball-08/small-sweep/controls/controls.py   # tool controls and mutants
    # after review 94: regrade at eca53889 (RC94), partial_classes, build_census on RC94; drop the stale
    # assert_hangs line of ieee80211_init_mesh_assoc_ie; regrade the three at bc4cfe5f; grade_reproduce
    # --write and ledger_sync --without-evidence --apply on that report
    # mesh-cases (49a53809): the 13 hand-case bodies (KEYS13) in two trees, with the pools (tree P) and without (NP)
    python3 -B tools/regress.py --keys KEYS13 -j 4 --receipts RCP --case-edges CEP --report RP.json   # tree P
    python3 -B tools/regress.py --keys KEYS13 -j 4 --receipts RCNP --case-edges CENP --report RNP.json # tree NP
    # esp_mesh_ap_list_find alone (5/11 in both trees), then
    python3 -B tools/grade_reproduce.py RA.json --raw-receipts RCA --commit 49a53809... --out S.json --date 2026-12-22 --write
    python3 -B tools/ledger_sync.py --without-evidence --apply RA.json
    # census (after the review-94 merge): RC94 (eca53889) with the 13 bodies' receipts replaced by RCP; PC = RC94's
    # partial_classes output with those 13 bodies' rows taken from partial_classes over the merged RC
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B evidence/c3-snowball-08/small-sweep/build_census.py PC.json RC local/embargo/claims-audit-held-names.json > census.json
