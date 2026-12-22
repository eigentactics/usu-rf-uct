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

- **TOUCH_Find_sync_ht20 (5 sites) and TOUCH_Find_sync_ht40 (10 sites): case debt** after the
  sc-fixture regrade (above; it was 17 and 14). Both need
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

## Fixture fix: allocating init stubs (sc-fixture, 2026-12-22)

Six stored-chain captures of the sweep did not grade per body. The wave49 stub for TOUCH_Init_glob
did nothing, so when a chain reached the guide lock with pTouchGlob NULL, the per-body run kept it
NULL. In the pipeline, where every archive body is real, the global had been allocated.

1. **Stub models** (`oracle/rv32/wave49_callbacks.py`, `INIT_MODELS`). Each follows its pinned
   body.
   - If the global is already set, nothing happens.
   - Otherwise one zeroed `_wifi_calloc(size, 1)` comes from the fixture allocator window, at full
     size, and counts as one allocation of the run. Its result is stored in the global, and on
     success the body's initial bytes are written.
   - The four models:

     | Stub | Global | Size | Initial bytes |
     |---|---|---:|---|
     | TOUCH_Init_glob | pTouchGlob | 420 | +118 = 0xff |
     | KISS_Init_Glob_Trans | pAkTrans | 216 | none |
     | KISS_Init_Glob_Diret | pAkDiret | 216 | none |
     | KISS_Init_guide_glob | pAKGuideGlob | 34 | none |

   - The KISS models are the coordinator's follow-up: the same gap.
   - Allocation-failure path not modelled. The already-approved KISS_Find_channel_end and _direct
     stored captures keep their recorded outcome, because `targets.sc_chain_cases` fails the model's
     allocation for them, as their chains did.
   - `tools/test_wave49_touch_glob.py` (tier 2) links each pinned body on its own and runs it in
     Unicorn. It checks the model's allocation size, global, block bytes and allocation count against
     it. A control model with a wrong initial byte is caught; so were deliberate mutations
     (TOUCH +117, Diret size 200).
2. **prune fix** (`sc_pipeline.prune`).
   - The problem: twins became variants (audit A-1222: up to three per labelled case, plus argument
     twins), so the position rule placed the stored block on the wrong cases. On the regenerated
     captures it kept ht40 0 of 4 and lost 14 ht20 sites.
   - The fix: `verify.py --case-edges` now tags each stored case and its twins with `"stored"`
     (`targets.SC_CHAIN_TAG`). `case_digest` leaves the tag out, so no override key changes. prune
     credits each stored case with the edges of every case carrying its tag; the position rule
     stays for untagged output.
   - `tools/test_sc_prune.py` has two new cases.
   - Re-pruning the other bodies' stored files with the fixed rule dropped only redundant cases:
     TOUCH_Deal_with 1, esp_smartconfig_start_local 1, esp_smartconfig_stop_local 4 and
     sc_wifi_scan_done all 9. Their regrade reaches the same edges as before.
   - It recovers nothing: cases the old rule dropped are gone from the files, and getting them back
     needs those bodies' original captures.
3. **Chains regenerated.**
   - Inputs: the sweep's 39 captures (seeds 11-13) and new searches. The new searches were seeds
     21-24 at 6000 iterations and seeds 31-38 at 20000 iterations against the remaining one-way
     sites, all at max length 40. Of the second set, seeds 32 and 36-38 added captures.
   - Converted and pruned, they leave 11 stored cases for TOUCH_Find_sync_ht20 and 3 for
     TOUCH_Find_sync_ht40.
   - Checks: all replay (`sc_pipeline.py verify`), `vendor-check` finds 0 matching windows, and the
     guide count is 0 in every stored case.
4. **Regrade** of all 102 libsmartconfig keys: every key passes. Edges changed only for these two
   bodies; the re-pruned bodies lost cases but no edges.
   - **TOUCH_Find_sync_ht20: 27/77 → 46/77.**
     - 15 of its 17 case-debt sites now have witnesses; 0x6a0 and 0x89a remain.
     - 0x372, 0x38e, 0x542 and 0x550 (never executed before) are now two-way.
     - 0xce, 0x37e and 0x4aa are now reached one way, so they join the case debt.
   - **TOUCH_Find_sync_ht40: 9/37 → 15/37.**
     - 4 of its 14 case-debt sites now have witnesses: 0x7e, 0xac, 0x1ae, 0x4a8.
     - 0x4ba and 0x4d0 are now two-way.
     - Still case debt: 0x10e, 0x116, 0x11e, 0x124, 0x12c, 0x132, 0x154, 0x1c6, 0x292, 0x300.
     - 0x21c is still analysis debt.
   - Both bodies stay partial. `ledger_sync.py --without-evidence` changed only these two
     branch_coverage values, and the libsmartconfig README row is now 904 / 1,357.
     [census.json](census.json) is updated to match.

## Reproduce

```sh
# sc-fixture: per seed (21-24 at 6000 iterations; 31-38 at 20000 against the remaining one-way sites)
uv run --script oracle/rv32/sc_pipeline.py search --targets TARGETS.json --iters N --seed S --max-len 40 --out pipe-sS.json
uv run --script oracle/rv32/sc_pipeline.py convert --chains pipe-sS.json        # each capture file
uv run --script oracle/rv32/sc_pipeline.py prune --chains oracle/rv32/sc_chains/TOUCH_Find_sync_ht20.json   # and _ht40
python3 -B tools/test_wave49_touch_glob.py   # tier 2: the init stub models against the pinned bodies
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
