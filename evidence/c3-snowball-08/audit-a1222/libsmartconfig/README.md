<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222, libsmartconfig (wave49): global-value screen, start precondition, regrade

Author: a1222-sc, 2026-12-22. This addresses the audit's WRONG finding 1 (`esp_smartconfig_start_local`
0x222→0x226) and its DOUBT on 0xee→0xf0. It also covers the cross-cutting finding that wave49 never
checked globals holding the fixture's fill pattern. Rulings applied: coordinator notes "2026-12-22
rulings: audit A-1222".

## Changes

- **Census.** `tools/mesh_global_writers.py` (libmesh screen (iii)) gained `--bodies-archive`,
  `--all-archives` (the 17 pinned archives, `.obj` members included) and `--data`.
  - With `--data`, initialized data is screened too: the admitted values are the linked initial value
    plus every store constant.
  - Without the new options the output is byte-identical: `w5x_global_writers.json`, regenerated, is
    unchanged.
  - Libsmartconfig run: `oracle/rv32/w49_global_writers.json`, with
    `--bodies-archive libsmartconfig.a --all-archives --data`. It is anchor- and addend-aware, the same
    engine as the libmesh census.
  - Regenerate:

        . $IDF_PATH/export.sh
        # FLAT: every member of the 17 pinned archives, extracted with ar x (unique names)
        python3 tools/mesh_stub_coupling.py FLAT oracle/rv32/w49_stub_callers.json COUPLED.json --args-only
        python3 -B tools/mesh_global_writers.py --coupled COUPLED.json --out oracle/rv32/w49_global_writers.json \
            --bodies-archive libsmartconfig.a --all-archives --data

- **Facts.** `oracle/rv32/w49_global_facts.json` holds proven values for fields whose only store writes
  a guarded register, which the census reports as `non_constant`:
  - `g_SC_Select` in {0..3};
  - `g_ET_TimeOut` in 15..255.

  The proof is `PROOF-w49-global-facts.md`, pending review.
- **Screen.** `targets._w49_stub_domain` now does two more things:
  - It labels a case beyond domain when a global field the body (or a `KEEP_REAL` callee) loads holds a
    value outside its census set or fact (`_w49_global_fields`). The label reads "global NAME+OFF = V:
    no in-domain writer stores it …".
  - It labels a case that breaks a documented API precondition (`_W49_PRECONDITIONS`). Only one applies:
    `esp_smartconfig_start_local` entered with `smartconfig_get_status` ≠ 0, which the 2026-12-22
    ruling and `esp_smartconfig.h` @attention 2 put out of domain.
  - Each labelled case gets in-domain twins, after the stub, band and flag fixes. The out-of-set fields
    take, in turn, the nearest, the smallest and the largest admitted value, with duplicates dropped.
- **Cases.** `case_families/wave49.py`: `TOUCH_Find_sync_ht40`'s targeted cases are repeated with a
  (g_sync_len_min, g_sync_min) pair that a writer stores together: 474/412 or 574/512. Their base has
  100/500, which the screen now labels. The repeats keep 0x1ba's equal arm in domain.

## Controls

`tools/test_wave49_globals.py`, 7 tests:
- the fill pattern 0x25242322 in g_SC_Select is labelled, and its twins hold 3 and 0;
- the values 0..3 are not labelled;
- the range fact rejects 14 and 256 and admits 15 and 255;
- precondition: get_status 1 or 3 is labelled and 0 is not, and the twin holds 0.

It also runs three mutations, each of which the screen must survive:
- **Census mutation 1.** Initialized data is unconstrained, as the census reads it without `--data`.
  The fill pattern then passes.
- **Census mutation 2.** The g_SC_Select fact is dropped. The fill pattern passes again.
- **Twin mutation.** The global fix runs before the g_change_ap fix. The twin then takes the census
  value 1 instead of PROOF-g_change_ap's 0, and `test_twin_keeps_the_flag_fix` fails.

This last bug was real. The first regrade showed it: `sc_cmp_bssid_crc` went 13/29 → 15/29, because
twins reached 0x28's out-of-domain arm. It is fixed in `51088c6e`, and the control
pins it.

`tools/test_wave49_domain.py` now accepts the two new label forms and checks each one against the body's
screened fields.

## Regrade (build host, nice 15, ulimit -v 12 GB)

- **Scope.** All 102 libsmartconfig ledger entries, graded with `tools/regress.py --case-edges` at
  origin/main `4014be75` (before) and at this branch (after).
- **Inputs.** The generated tables are as in audit A-1222 (`generated-tables.sha256`). The 10 `sc_cases`
  pools come from another host's earlier pool tree.
- **Pool reproducibility.** Six of these pools were regenerated from the manifest on the build host and are
  byte-identical to those copies. `sc_recv_completed`'s regeneration fails at main with "base case 15
  fails on retail". That is a reproducibility gap at main, not caused by this change, and is reported
  for follow-up.
- **Before.** All 102 bodies equal the ledger.
- **After.** All 102 pass. Three entries change (`lowering.json`); the other 99 are unchanged.

| Key | Before | After | New one-way | Proof for review |
|---|---|---|---|---|
| esp_smartconfig_start_local | whole, 12/24, strong | whole, 10/24, partial | 0x222, 0xee | PROOF-esp_smartconfig_start_local-0x222.md, -0xee.md |
| sc_PackCallback | whole, 12/12, strong | whole, 11/12, partial | 0x82 | PROOF-sc_PackCallback-0x82.md |
| TOUCH_Deal_with | whole, 175/245, partial | whole, 174/245, partial | 0x2ae | none: an in-domain twin needs a password longer than 64 bytes through the decoder model (open) |

Bodies where the screen labelled cases and the twins restored every arm:
- `sc_recv_callback_ht40_ctrl` (g_touch_timeout, ht40_state);
- `TOUCH_Find_sync_ht40`;
- `ht40_scanning_sync_frame`;
- `sc_ht40_get_qos_auth_group_info`;
- `sc_listen_next_channel` (CHANGE_CH_FREQ);
- `sc_channel_timer_cb_local`;
- `sc_wifi_scan_done`;
- `esp_smartconfig_get_type`;
- `sc_recv_callback_broadcast`;
- `TOUCH_Find_sync_ht20` and `_end`.

Approving the proofs restores strong for `esp_smartconfig_start_local` and `sc_PackCallback`.
`ledger_sync` does this once the sites are listed in `tools/infeasible_sites.json`.

## Open items

- **A dead writer.** `esp_smartconfig_internal_set_encrypt` has no caller in the 17 archives or in
  ESP-IDF. It is a headerless export, so outside the domain.
  - The census still counts it as a writer, which is conservative: it admits more values.
  - It is the only non-initial writer of g_pwd_max_len (99), g_sync_len_min (474), g_sync_min (412)
    and g_encrypt_enable.
  - Treating it as dead would narrow these fields to their initial values. It would also make
    `TOUCH_Find_sync_ht40`'s "length ≤ 573" arm (0x21c) infeasible.
  - Whether that tightening is wanted is a domain question for the coordinator.
- **Joint states.** The twins pick each out-of-set field on its own. A joint state that no writer
  produces is still possible, for example g_sync_len_min 474 with g_sync_min 512. That is the same
  limitation the libmesh screen (iii) states. The `TOUCH_Find_sync_ht40` repeats use real pairs.
