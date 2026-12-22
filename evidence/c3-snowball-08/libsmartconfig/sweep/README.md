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

- **TOUCH_Find_sync_ht20 and TOUCH_Find_sync_ht40 case debt: closed** by sc-lengths (section
  below). TOUCH_Find_sync_ht20 0x6a0 is analysis debt, not case debt; 0x972, first executed by
  those cases, is new case debt (below).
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
     stored cases use the fixture allocation-failure mask (`targets.sc_chain_cases`); their grades
     are unchanged.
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

## Sync-window guidance (sc-lengths, 2026-12-22)

Built on claude/sc-fixture (1849267e). Closes the case debt of the two sync bodies with the first
option above: the chain search now generates frames at the thresholds the bodies compare against.

1. **What the bodies test** (from the pinned bodies; offsets are section offsets).
   - Both accept a received length (the low 12 bits of the rx_ctrl length word) only in
     [g_sync_len_min, 640]. TOUCH_Find_sync_ht40 ignores a length already in its history;
     TOUCH_Find_sync_ht20 ignores a frame whose sequence number is the last one in that history
     and whose length matches a stored length.
   - Each earlier length within 3 of it counts as a match. At the third match the sum and the
     product of the three differences must each be +-2 or +-6. Then the RSSI stored with each match
     must be within 20 of this frame's RSSI.
   - TOUCH_Find_sync_ht40 runs on frames the driver reports as MISC (type 3); TOUCH_Find_sync_ht20
     runs on DATA frames and keeps separate histories for frames addressed to the group address
     (the AP's relay) and frames sent to it (the phone's uplink), each with the last 802.11
     sequence number.
   - Our sender's guide pass (515, 514, 513, 512, repeated) only ever gives the negative sum and
     product classes, all differences negative, and the template's one RSSI, so the positive
     classes, mixed signs, RSSI mismatches, retransmissions and the second detection on another
     channel had no witnesses.
2. **`sc_pipeline.py search --sync-guide`** (search guidance only; off by default, so earlier seeds
   reproduce; the budget records the flag). Per chain it chooses:
   - the guide pass: unchanged, the usual four lengths in another order, four consecutive lengths
     shifted along the window (up to one past either edge), or four distinct lengths within a span
     of 7 (`sync_guide`);
   - link-layer retransmissions (the last frame again, same length, sequence number and PN);
   - both the phone's ToDS uplink and the AP's FromDS relay of each payload;
   - per-frame RSSI (spread, weak, or swinging over the whole int8 range, ruling 2026-12-19);
   - the share of frames reported as MISC (none, half or all);
   - a sender heard on whatever channel the device listens on (the frame still reports the
     device's channel, as `check_event` requires).
   All of these are frames a station can send: received ESP-Touch frames with any bytes are in
   domain, so none of them bounds the domain.
3. **`--no-alloc-fail`**: every allocation in a chain succeeds (the random stream is unchanged).
   Every chain stored here was searched with it.
4. **Runs** (a build host, nice 15): seeds 521-526 at 3000 iterations and max length 80, 531-534 at
   500 iterations and max length 500 (the TOUCH_Find_sync_ht20 0x89a arm needs the decoder to
   have reached its final state first), and, against TOUCH_Find_sync_ht40 0x1c6 alone, seeds
   541-548 at 4000 iterations and max length 120 (seed 543 found it). Converted: seeds 533, 534 and 543. After prune:
   TOUCH_Find_sync_ht20 keeps its 11 stored cases and gains 4 (15); TOUCH_Find_sync_ht40 goes from
   3 to 8. All replay (`verify`), `vendor-check` finds 0 matching windows.
5. **A C fix the new cases forced.** A TOUCH_Find_sync_ht40 case whose sum is in class but whose
   product is not graded as a behaviour failure (return -18 against retail's -22). Retail runs the
   second product test on the product with bit 2 cleared and leaves that value in the return
   register; the C returned the unmasked product. The C now keeps the masked value, and every case of
   the body passes.
6. **Regrade** of all 102 libsmartconfig keys: every key passes.
   - **TOUCH_Find_sync_ht20: 46/77 -> 50/77.** 0xce, 0x37e, 0x4aa and 0x89a are now two-way.
     0x6a0 stays one-way and is analysis debt: its missing arm (the fall-through) needs the length
     the body stored in the AP-list node earlier in the same call (this frame's length, already
     checked against g_sync_len_min, now 574) to read 573 or less when it is reloaded. Only a write by a callee in
     between (timer adapter slots, esp_wifi_set_channel, TOUCH_Init_glob, log callbacks) could do
     that, so closing it needs their write-set summaries and a points-to bound on the node, as for
     TOUCH_Find_sync_ht40 0x21c. Its old witnesses were twins at the dead writer's 474.
     0x972 is executed for the first time (by the 0x89a case), one way only: the state word it
     tests was 1 there; the other arm needs another non-zero state. It is case debt.
   - **TOUCH_Find_sync_ht40: 15/37 -> 26/37.** All ten case-debt sites are two-way: 0x10e, 0x116,
     0x11e, 0x124, 0x12c, 0x132, 0x154, 0x1c6, 0x292, 0x300. 0x21c is still analysis debt.
   - Both bodies stay partial. `ledger_sync.py --without-evidence` changed only these two
     branch_coverage values; the libsmartconfig README row is now 919 / 1,357.
     [census.json](census.json) is updated to match.

## Reproduce

```sh
# sc-lengths: seeds 521-526 (3000, max length 80), 531-534 (500, 500); then 541-548 (4000, 120) against
# {"TOUCH_Find_sync_ht40": {"0x1c6": ["0x1ca"]}}; TARGETS.json: the two bodies' open sites in census.json as
# sc-fixture left it, each with its reached outcomes
uv run --script oracle/rv32/sc_pipeline.py search --targets TARGETS.json --iters N --seed S --max-len L --sync-guide --no-alloc-fail --out pipe-sS.json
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
