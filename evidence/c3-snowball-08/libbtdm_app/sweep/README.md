<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libbtdm_app: post-screen census of the partial bodies' one-way sites (bt-sweep, 2026-12-22)

**Question.** After the BT domain screens (i)–(iii), the pointer-argument screen and review 79 (main
`c6f9d5b8`), which one-way sites of the libbtdm_app.a `partial` bodies can close, and what blocks
each of the others? This is the libpp/libphy sweep method ([../../libpp/sweep2/](../../libpp/sweep2/README.md),
libphy/sweep) applied to libbtdm_app. It replaces the triage of [../strength/](../strength/README.md)
(2026-12-21, before the screens).

**Scope.** At main `f3b588a7`, 417 libbtdm_app.a entries (both ledger spellings, archive sha256
`2c503e2f…`) are `partial`.
- 44 carry a `strength_hold` (the held domain-check hold, audit holds): counts only.
- 22 more are held (private; see coordinator): counts only.
- The other **351** are the census: 319 with an in-domain caller and 32 in the README's "Not in the
  default domain" column (`tools/c3_dispositions.py`).
- `libbtdm_app_flash.a` (the RUN_IN_FLASH_ONLY build, default n) is a different archive and is not
  in scope.

**Inputs.**
- Grading: `tools/regress.py --keys` with `--case-edges` on a build host (nice 15,
  `ulimit -v`), with the development `btdm_cases` pools and the generated tables of oracle/README.md:
  351/351 passed in 101 s. Every receipt's branch coverage equals the ledger's except three bodies that
  regrade higher (below). `tools/partial_classes.py`: 948 one-way sites, letters b 408, u 284, n 178,
  a 78.
- Screens: `oracle/rv32/btdm_stub_returns.json` (i, exact result sets), `btdm_stub_coupling.json`
  (twinnable pairs), `btdm_caller_args.json` (ii), `btdm_global_writers.json` (iii, with A-BTIFINIT).
- Rulings through COORDINATOR-NOTES 2026-12-22: the BT domain (2026-12-21), the BT strength and screen
  rulings (bt-strength, bt-audit, bt-audit-2, bt-screen2, bt-ptrscreen), review 78 (guarded
  arguments), review 84 (constant-args classes F and B), the coupling rule.
- Site facts: [sitefacts.py](sitefacts.py) records, for every site, the definitions of each tested
  register that reach it over the body's control-flow graph. Its output holds instruction text, so it
  stays under `local/`.

## Outcome

[census.json](census.json) lists every site of the 344 bodies that have one, with its regress letter,
the outcomes reached, any beyond-domain label reasons, its class, a note and, for analysis debt, the
missing premise (`lemma`). [build_census.py](build_census.py) regenerates it. The build fails on an
unclassified site, and on a receipt whose branch coverage differs from the ledger's outside the three
known bodies. The classes are decided mechanically (the order is in the builder's docstring): the
tested value is evaluated over the screens' value sets wherever every reaching definition is a
constant, a screened argument, an exact callee result or a screened global field.

| Class | Sites | Bodies | What it means here |
|---|---:|---:|---|
| approved | 32 | 24 | `r_lld_test_start` 0x342, 0x69e (review 79; the body is partial for other sites), the 16 sites of [PROOF-constant-args-bt.md](PROOF-constant-args-bt.md) (review 87, [REVIEW-87.md](REVIEW-87.md)) and the 14 of [PROOF-guarded-args-bt.md](PROOF-guarded-args-bt.md) (review 91, [REVIEW-91.md](REVIEW-91.md)) |
| constant-args F (review 84) | 7 | 4 | every real call site passes a constant (screen (ii)) and none takes the missing arm, but not in the approved proof: 4 test a shift, mask or offset of the argument, and 3 were not attempted |
| guarded-args (review 78) | 1 | 1 | `llm_util_check_mesh_adv_report_list` 0x1a: an entry NULL test of an argument every real call site passes an address in, but no in-domain case reaches the site, so it needs a case first (the other 14 guarded sites are approved, above) |
| case debt | 66 | 51 | a value the screens admit takes the missing arm: 44 are callee results whose callee is coupled (the case must make the result consistent with the state the callee reads), 2 uncoupled callee results, 15 real call sites' arguments or global values no twin used, 5 HCI parameter bytes. 51 of the 66 arms were reached only by labelled cases; an in-domain case must also put the labelled inputs (mostly coupled callee results) in their sets |
| domain-excluded (ruling) | 51 | 31 | the body's terminal disposition is outside the default domain (no-c3-caller or disabled-by-esp-idf) |
| analysis debt | 791 | 276 | no screen fixes the tested value; `lemma` names what is missing (below) |

That is 948 sites in 344 bodies. Analysis debt by missing premise:

| Missing premise (`lemma`) | Sites |
|---|---:|
| unreached block: no case reaches the site | 163 |
| callee result not exact in screen (i), or a field of a returned object | 151 |
| computed or merged value: value-range analysis | 116 |
| caller-supplied value screen (ii) does not fix | 96 |
| heap or table object behind a ROM-bound pointer (`btdm_env_p`, `p_llm_env`, coexistence hooks, OS adapter) | 82 |
| assert arm: hang-outcome grading or an infeasibility proof | 75 |
| heap field: points-to lemma | 40 |
| `g_bt_plf_log_level` writers ([../strength/](../strength/README.md)) | 27 |
| stack object filled by a callee or caller frame | 27 |
| `sdk_cfg_priv_opts` fields (escaped object) | 14 |

**Fully two-way bodies (7): promoted.** `coex_schm_btdm_callback`, `esp_ble_clear_all_rxerr_cnt`,
`llm_scan_check_mesh_adv_data`, `r_hci_pack_bytes`, `r_sch_prog_end_isr_handler`, `r_sch_prog_rx_isr`
and `r_sch_prog_tx_isr` have no one-way site in today's receipts. The last three regrade above the
ledger (6/7 → 7/7, 3/4 → 4/4, 3/4 → 4/4), as bt-strength saw on 2026-12-21. Their ledger notes kept
them partial until the BT domain screen was complete. The coordinator ruled on 2026-12-22 (screens
(i)–(iii) on main) that each may be promoted if every arm of every site is reached by at least one
case no screen labels. Checked per arm from the regrade's `--case-edges` and the receipts'
`beyond_domain_cases`, after removing the stale `verify.py` exemption entries of five of them
(regrade at 469ba075, 7/7 accepted):

| Body | Cases (labelled) | Sites | Arms with an unlabelled witness |
|---|---:|---:|---:|
| `coex_schm_btdm_callback` | 37 (12) | 2 | 4/4 |
| `esp_ble_clear_all_rxerr_cnt` | 26 (1) | 1 | 2/2 |
| `llm_scan_check_mesh_adv_data` | 37 (0) | 8 | 16/16 |
| `r_hci_pack_bytes` | 25 (0) | 2 | 4/4 |
| `r_sch_prog_end_isr_handler` | 24 (0) | 7 | 14/14 |
| `r_sch_prog_rx_isr` | 40 (20) | 4 | 8/8 |
| `r_sch_prog_tx_isr` | 40 (20) | 4 | 8/8 |

All seven pass; none fails. `tools/grade_reproduce.py --write` and `tools/ledger_sync.py --apply`
made them `strong` (branch coverage of the three r_sch_prog bodies raised), and the top-level README
is recounted (libbtdm_app 820 strong, 379 partial). The criterion is the ruling's: a screen-unlabelled
case. bt-strength's caveat on `r_sch_prog_rx_isr` 0x8e (whether a pending entry with a NULL callback
is in domain) is about state no screen covers yet, as for every other strong libbtdm_app body.

## The cheap class taken: constant-args F

Case debt is larger, but two thirds of it rests on coupled callees: a case there needs a fixture hook
that computes the callee's result from the case's state, or the ROM read-set census, per body. The
largest class an approved rule covers is constant-args F. [PROOF-constant-args-bt.md](PROOF-constant-args-bt.md)
carries review 84's class F over to 16 sites in 13 bodies, with the caller set from screen (ii) and the
body-side check [site_regs_bt.py](site_regs_bt.py) (review 84's D, I and K, plus a check of the
branch's second operand and an outcome check over every caller constant; six controls, each fails;
[site-regs-bt.out.txt](site-regs-bt.out.txt)). Review 87 approved it, and the 11 bodies with no
other one-way site are now strong (below).

**Ledger.** The seven promotions above, and after review 87 (all 16 sites approved; `tools/infeasible_sites.json`;
regrade of the 13 bodies at cbeb5d1b, 13/13 accepted; `grade_reproduce --write`, `ledger_sync --apply`) 11
more partial → strong: `r_ke_event_callback_set`, `r_ke_event_clear`, `r_ke_event_set`, `r_llc_proc_err_ind`,
`r_llc_proc_get`, `r_llc_proc_reg`, `r_llc_proc_timer_pause_set`, `r_llc_proc_unreg`,
`r_lld_con_activity_offset_compute`, `r_rw_crypto_aes_encrypt`, `r_rwip_wlcoex_set`.
`r_rw_crypto_aes_result_handler` and `r_sch_slice_fg_remove` stay partial on other sites. The top-level
README is recounted. After review 91 (all 14 guarded sites approved; regrade of the 10 bodies at
cbeb5d1b, 10/10 accepted; `grade_reproduce --write`, `ledger_sync --apply`) 4 more partial → strong:
`r_bt_rf_coex_cfg_set`, `r_bt_rtp_apply_rule_cs_idx`, `r_co_util_read_array_size`,
`r_lld_con_evt_sd_evt_time_get`; the other six keep other one-way sites. The top-level README now reads
libbtdm_app 835 strong, 364 partial.
census.json keeps its base-commit scope (the 351 bodies partial at f3b588a7); the 30 proved sites are now class
`approved`.

## Files

| File | What |
|---|---|
| [census.json](census.json), [build_census.py](build_census.py) | the census and its generator |
| [sitefacts.py](sitefacts.py) | reaching definitions of the tested registers (output local: it holds instruction text) |
| [PROOF-constant-args-bt.md](PROOF-constant-args-bt.md), [REVIEW-87.md](REVIEW-87.md) | 16 class-F sites; approved by review 87 |
| [site_regs_bt.py](site_regs_bt.py), [site-regs-bt.out.txt](site-regs-bt.out.txt) | the proofs' body-side check and its output (controls included) |
| [PROOF-guarded-args-bt.md](PROOF-guarded-args-bt.md), [REVIEW-91.md](REVIEW-91.md) | 14 guarded-args sites; approved by review 91 |
| [addr_args.py](addr_args.py), [addr-args.out.txt](addr-args.out.txt) | the guarded proof's caller-side check: what every call site passes (held callers written "(held)"; its input [guarded-sites.json](guarded-sites.json) is screen (ii)'s site list without the held caller's 3 sites, whose complete form stays in local/embargo; controls k1–k5 and caller mutants m1, m2) |

## Commands

    # KEYS: the 351 keys above (needs the untracked held list local/embargo/bt-sweep-held.json from the
    # coordinator). Build host with ESP-IDF v6.1.1, the btdm_cases pools and the generated tables.
    python3 -B tools/regress.py --keys KEYS -j 8 --case-edges CE --receipts RC --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    A=$IDF_PATH/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a
    S=evidence/c3-snowball-08/libbtdm_app/sweep
    python3 -B $S/sitefacts.py $A PC.json RC local/bt-sweep/facts.json
    python3 -B $S/build_census.py PC.json RC local/bt-sweep/facts.json > $S/census.json
    python3 -B $S/site_regs_bt.py $A > $S/site-regs-bt.out.txt
