<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libsmartconfig post-audit sweep (sc-sweep, 2026-12-22)

Built on claude/a1222-scmesh (bb03565d). Census of every one-way branch site of the 102
libsmartconfig bodies that is not in `tools/infeasible_sites.json`, with today's screens
(wave49 reviewed facts and argument rules, the order-independent global census, and the
dead-writer exclusion), then closing what could be closed.

## Census

Baseline regrade (all 102 keys, this branch before any change): 5 bodies are partial in the
default domain, with 7 open one-way sites; `sc_get_ssid_passwd` also carries the audit hold.
6 of the 7 sites are held (private); see coordinator. The rest are below. After the changes,
[census.json](census.json) lists every open site that is not held, with its status.

| Body | Before | After | Open sites now (not held) |
|---|---|---|---|
| TOUCH_Deal_with | 174/245 partial | 171/245 partial | none (4 approved infeasible, review 77) |
| TOUCH_Find_sync_ht20 | 52/77 partial | 27/77 partial | 17, case debt |
| TOUCH_Find_sync_ht40 | 27/37 strong | 9/37 partial | 15: 1 analysis debt, 14 case debt |
| sc_get_ssid_passwd | 67/110 partial (held) | 67/110 partial (held) | none; hold now rests on 0x6d6 only |

## Review 77 (2026-12-22)

- **Approved:** the dead-writer premise and the four narrowed globals (§2-§3); TOUCH_Deal_with 0x9e4,
  0xbfa, 0x1714 and 0x1926 (§4), now in `tools/infeasible_sites.json` with reviewer "independent Claude
  reviewer (coordinator-run), infeasible-review-77, 2026-12-22"; the mask_data fact; the 0x2ae twins.
- **Changes:** TOUCH_Find_sync_ht40 0x21c stays analysis debt (§5 lists what closing it needs).
- **Text fixes applied:** §5's TOUCH_Init_glob description and the TOUCH_Deal_with frame-word writer;
  `tools/dead_writers.py` now reads every ESP-IDF file (no suffix or `lib/` filter; only `.git` and the
  prebuilt ar/ELF binaries are skipped).
- TOUCH_Deal_with stays partial: its one remaining open site is held.

## Changes

1. **Dead writer: `esp_smartconfig_internal_set_encrypt`.**
   - `tools/dead_writers.py` is a reference scan over the 17 pinned archives and ESP-IDF. It works
     through symbol and section indices, so section symbols and local labels count, and it fails
     closed. Controls are in `tools/test_dead_writers.py` (tier 2).
   - `tools/mesh_global_writers.py --dead-writers` runs that scan and drops the dead function's
     stores, recording them under `dead_writers`.
   - `oracle/rv32/w49_global_writers.json` was regenerated with
     `oracle/rv32/w49_dead_writers.json`. A run without the option reproduces the tracked file byte
     for byte.
   - Four rows narrow: g_encrypt_enable {0}, g_pwd_max_len {64}, g_sync_min {512}, g_sync_len_min
     {574}.
   - Proof: [PROOF-dead-writer-set_encrypt.md](PROOF-dead-writer-set_encrypt.md).
2. **mask_data fact.** `w49_global_facts.json` gains `mask_data+0:1` in
   {0, 2, 8, 10, 16, 18, 24, 26}, the closure of sc_set_mask_status's constant-argument calls. It
   labels 7 `sc_get_ssid_passwd` cases whose fixture byte is 1.
   Proof: [PROOF-mask_data-closure.md](PROOF-mask_data-closure.md).
3. **TOUCH_Deal_with 0x2ae.**
   - The taken arm needs a received password length above g_pwd_max_len, which is now fixed at 64.
   - That is in domain under the 12-18 domain rules: received frames carry any bytes. The ESP-Touch
     sender format bounds what a conforming phone sends, not what a peer can send. The length is the
     decoded byte of datum index 1, and no other state field records it.
   - `domain_overrides.json` adds twins of cases 332 and 342 with pTouchGlob+119 = 65 and 255
     (`"label": false`). 0x2ae is now reached both ways.
4. **TOUCH_Find_sync_ht20 stored chains.**
   - `sc_pipeline.py search` over the body's one-way sites (seeds 11-13, 4000 iterations, max length
     40), then `convert` and `prune`.
   - Two stored cases were kept: `oracle/rv32/sc_chains/TOUCH_Find_sync_ht20.json`.
   - They run real transitions at the linked thresholds and take the body from 19/77 to 27/77 after
     the census change.
   - The TOUCH_Find_sync_ht40 captures added no edge after pruning, so no file was written for it.
5. **Ledger** (`tools/ledger_sync.py --without-evidence` on the final regrade): TOUCH_Find_sync_ht40
   strong -> partial at 9/37, TOUCH_Find_sync_ht20 52/77 -> 27/77, TOUCH_Deal_with 174/245 -> 171/245.
   No other entry changed.

## What the dead-writer ruling did

- It closes nothing by itself.
- It makes four TOUCH_Deal_with sites (0x9e4, 0xbfa, 0x1714, 0x1926) provably one-way; review 77
  approved them.
- It makes TOUCH_Find_sync_ht40 0x21c one-way. Review 77 asked for changes to that proof, so the site
  is analysis debt.
- It removes the witnesses the two sync bodies had through twins at the dead writer's values
  (412/474). Those arms are still in domain; they need frames sized for 512/574. This is case debt,
  and the chain search above recovered part of it.

## sc_get_ssid_passwd audit DOUBT arms

- **0x256 -> 0x392 and 0x398 -> 0x3e0.**
  - The path from entry to these arms reads only mask_data (bits 2 and 8), SnifGlob+24 (enable_log)
    and stub results. The slot argument is dead on this path.
  - All three are now screened: the mask_data fact, the review-74 argument rule (enable_log in
    {0, 1}) and the stub-result tables. The final regrade still has in-domain witnesses: 64 and 20
    cases.
- **0x3ee -> 0x3f0.** It needs `esp_wifi_set_promiscuous` to fail. That result is screened by the
  stub table, and 22 in-domain witnesses remain.
- **0x6d6 -> 0x6d8 (the real decoder callee fails).** Still unchecked. Its witnesses are the
  branch-override cases and their argument twins. Their decode tables have count-0 slots from the
  fixture, and nobody has shown that sc_recv_completed can leave a table in that state when the body
  is called. None of the received-table or received-header cases reaches 0x6d8.
  - **Blocker:** either a check that the witnesses' tables are ones sc_recv_completed writes, or a
    stored chain that reaches 0x6d8.
- The hold stays until that is done (the mask_data fact is approved, review 77).

## Remaining blockers

- **TOUCH_Find_sync_ht20 (17 sites) and TOUCH_Find_sync_ht40 (14 sites): case debt.** Both need
  in-domain frames at g_sync_min 512 / g_sync_len_min 574. Options:
  - a longer chain search with sender lengths shifted to the linked thresholds
    (`sc_pipeline.sender_lengths`);
  - a twin rule that shifts the frame length and the stored length history together with the
    thresholds, which would need an equivalence argument for review.
- **TOUCH_Find_sync_ht40 0x21c:** review 77 asked for changes, so it is analysis debt. Closing it
  needs frame provenance, a writer census bounding glob+84, write-set summaries for the timer, calloc,
  restart and log callees, and the named hook windows (PROOF-dead-writer-set_encrypt §5).
- **sc_get_ssid_passwd:** 0x6d6 (above).
- **6 held sites:** held (private); see coordinator.

## Reproduce

```sh
. $IDF_PATH/export.sh
python3 -B tools/dead_writers.py esp_smartconfig_internal_set_encrypt
# FLAT: every member of the 17 pinned archives, extracted with ar x (unique names)
python3 tools/mesh_stub_coupling.py FLAT oracle/rv32/w49_stub_callers.json COUPLED.json --args-only
python3 -B tools/mesh_global_writers.py --coupled COUPLED.json --out oracle/rv32/w49_global_writers.json \
    --bodies-archive libsmartconfig.a --all-archives --data --dead-writers oracle/rv32/w49_dead_writers.json
python3 -B tools/regress.py --keys KEYS --receipts R --case-edges E --report REPORT   # the 102 libsmartconfig keys
```

The regrade ran on a build host (nice 15, `ulimit -v` 12 GB; the chain search used 40 GB of address
space because Unicorn's translator buffers need it). The tree had the generated tables and pools of
the a1222-scmesh regrade.
