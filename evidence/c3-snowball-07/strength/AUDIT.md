<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 snowball 07, batch 4: counted-arm domain audit of the remaining partial libpp bodies

> **Lemma M withdrawn (2026-12-19, libpp gap audit, `evidence/c3-snowball-08/README.md`).**
> `g_mesh_is_started` is written: `ieee80211_mesh_quick.o` (libnet80211) stores it through its
> section anchor `.LANCHOR4` (`.dram1.2`). `ieee80211_mesh_quick_init` +0x164 stores 1, and
> `ieee80211_mesh_quick_deinit` +0x80 stores 0; both are reached in domain from `esp_mesh_start`.
> The scans behind the lemma resolved symbols only. Every statement below that `g_mesh_is_started`
> is 0, never written, or excluded by lemma M is void. The infeasible sites resting on it are
> withdrawn from `tools/infeasible_sites.json`.

The audit covers the 21 libpp bodies that were still `partial`, under the 2026-12-18 domain
rulings: callee returns the real callee can produce, globals some in-domain writer stores,
arguments from real callers including ROM patch-table callers, and received bytes.
`audit-A.md`..`audit-D.md` have one line per site: the reaching case, why its inputs are or are not
in domain, and a verdict (IN, OUT, UNSURE).

Four agents drafted those files in parallel from the same brief: TX path, RX/buffers, pm, and
AMPDU/rate control. I re-checked the structural claims below directly, and the per-site lines are
their analysis. The audit changes no ledger value. A body is promoted only after its OUT arms have
in-domain cases or reviewed proofs.

## Facts checked directly (they cut across bodies)

- **`g_mesh_is_started` is never written; it is a constant 0** (the initial value of
  `.dram1.2` in libnet80211 `ieee80211_mesh_quick.o`).
  - Across all 17 C3 archives, the relocations naming it are loads only: libpp has 28, all `lbu`,
    and libmesh `mesh_parent.o` has one `lbu`.
  - The one other reference is libnet80211 `net80211_data_ptr_init`, which forms its address to
    store in `g_mesh_is_started_ptr` (0x3fcdf8d8).
  - Mask ROM (rev0, rev3, rev101) reads it only through that pointer, and every use is `lbu`.
  - No ESP-IDF source names it.
  - Consequence: every case that sets it is out of domain, and code behind a "mesh started" test
    is unreachable in domain. That covers `pm_allow_tx` 0x18 and everything after it,
    `rcReachRetryLimit` 0x9c/0xa4, `pm_tbtt_process` 0x14e (through `pm_mesh_set_next_tbtt`) and
    `lmacSetTxFrame` 0xa2/0xb2. The 0x38 concurrency question for `pm_allow_tx` is moot: that site
    is never reached in domain.
- **ROM-bound bodies.** `esp32c3.rom.ld` assigns `ppEnqueueTxDone`, `ppRecycleRxPkt`,
  `ppResortTxAMPDU`, `wDev_IndicateAmpdu` and `pm_allow_tx` to mask-ROM addresses. The assignment
  takes precedence, so a retail image runs the ROM body and the libpp body is not linked. The audit
  found the libpp sections under "Discarded input sections" in a retail link map of the C3
  diagnostic.
  - `esp32c3.rom.eco7.ld`, used for builds whose minimum revision selects ECO7, does the same for
    `esf_buf_alloc_dynamic` and `ppProcTxSecFrame`.
  - Our C for these bodies runs only in a `C3_ROM_OVERRIDE` image. The oracle grades it against
    the libpp body, which a retail image never runs.
- **`ppAddTimCount`** has no caller in any C3 archive, no ROM-table slot and no ROM copy. Its
  section is discarded in the retail link map. It is already in batch 3's `no-c3-caller` set
  (`../dispositions.json`, merged); grading it any further is moot. (Corrected 2026-12-18: an
  earlier version of this file said batch 3 had left it out.)
- **`g_offchan_packet_lifetime`** has one relocation pair in all 17 archives, a read in libpp
  `pp.o`, and nothing in `esp32c3.rom.ld`. It is constant 0, which makes `ppProcessLifeTime` 0x84
  one-way in domain.
- **`hal_crypto_set_key_entry`** (my own check):
  - 0x5a's "misaligned temporary" arm is reached only by case 5, whose stubbed malloc returns an
    odd address. ESP-IDF's heap returns aligned blocks, so the arm is out of domain and a proof
    candidate.
  - 0x24, the unaligned-key arm, is open: `mt_set_lmk` passes an aligned `node+168`, and the
    supplicant key buffers that go through libnet80211 are not traced. The sites downstream of it
    wait on that.

## Per-body result (OUT/UNSURE arms and what they need; details in audit-*.md)

| Body | Counted now | Result |
|---|---|---|
| `pm_allow_tx` | 5/6 | ROM-bound. In domain only 0x4a is two-way; 0x18 and the code behind it need the `g_mesh_is_started` lemma |
| `rcReachRetryLimit` | 4/6 | 0xc2 and 0xd0 IN; 0x9c and 0xa4 need the mesh lemma; 0xa and 0x44 are assert guards (`eb+44` non-NULL lemma) |
| `pm_tbtt_process` | 17/18 | 10 IN; 0x14e needs the mesh lemma; six sites wait on the `tbtt_quick_wake` ruling below; 0x182 and 0x1a0 need a new case with +468=0 |
| `pm_coex_tbtt_process` | 15/16 | 7 IN; 0x9a needs a new case; proof candidates: `started` is non-zero on entry, `+542` is 0 outside `pm_off_channel`; 0x76/0xf2 UNSURE |
| `pm_coex_recalculate_wifi_time_slice` | 9/10 | 5 IN; the only caller chain passes force=1, so 0x34–0x54 are proof candidates and 0x28 needs a force=1 case |
| `pm_coex_separate_connectionless_window` | 28/29 | 18 IN; 5 arms need new cases (32-bit wrap and window-hi values); 6 proof candidates |
| `lmacSetTxFrame` | 26/27 | 11 IN. New cases: the fixtures put 1000 in `lmacConfMib+0` (only ever 1536) and invalid TID/AC pairs in word 1. Rulings needed: `lmacConfMib+8` (undeclared `esp_wifi_internal_set_msdu_lifetime`) and +46 (undeclared `esp_wifi_set_11b_tx_plcp`) |
| `ppTxPkt` | 11/12 | 2 IN; 5 arms need new cases (realistic buffer types, valid TID/AC, sec with a real buffer); 4 proof candidates |
| `ppProcTxSecFrame` | 6/7 | 1 IN; one new case family (prefixed frames, cipher in {0,3,4,9}, spacing in {20,148}, a real header length) covers the rest. ECO7 binds it to ROM |
| `ppCalTxAMPDULength` | 19/20 | Every case lacks the bit both real callers require (head frame word 0 bit 18); a re-run with it set should keep the outcomes. Then 0x288 needs a case, 0x46 is a proof candidate, 0xd6 UNSURE |
| `ppProcessLifeTime` | 6/8 | 0x1a and 0x28 IN; new cases for 0x34, 0x40, 0x4a and 0x84; `g_offchan_packet_lifetime` is constant 0 |
| `ppRxFragmentProc` | 32/33 | 8 IN. The fixtures' fragment-age limit (`lmacConfMib+16`, 512 in domain) and reassembly limit (`pTxRx+952`, 1600/2212) are out of domain; a re-run with those values should bring the 0x2c–0x468 group in. 0x66 is a proof candidate, 0x23e needs a cheap alg-3 case |
| `esf_buf_alloc_dynamic` | 10/11 | 1 IN; 5 arms need new cases (real buffer type and limit pairs, allocation failure); 3 proof candidates; 0x124 UNSURE. ECO7 binds it to ROM |
| `wDev_AppendRxBlocks` | 6/7 | 0x58 IN; four sites are IN once the list head is a different descriptor from `first`; 0xe2/0xe8 wait on a ruling about what the MAC descriptor registers read; 0xc0 needs a higher instruction cap |
| `ppResortTxAMPDU`, `ppEnqueueTxDone`, `ppRecycleRxPkt`, `wDev_IndicateAmpdu` | — | ROM-bound (above); the libpp body never runs in a retail image. `wDev_IndicateAmpdu`: no flash caller, not in the ROM table, and the rev3/rev101 ROM copies are a bare `ret` |
| `ppAddTimCount` | 22/25 | No caller anywhere (above): already a batch 3 disposition |
| `hal_crypto_set_key_entry` | 8/9 | 0x5a OUT (allocator alignment); 0x24 and its dependants open (key alignment) |
| `pm_handle_tbtt_interval` | 6/8 | Done earlier (stored DTIM period never 0) |
| assert-hang bodies (`ppAssembleAMPDU`, `pm_coex_recalculate_wifi_time_slice` 0xae, ...) | — | Proofs, low priority (ruling 4). A shared lemma that a TX frame's `eb+44` is never NULL would cover several |

## Rulings needed

1. **ROM-bound bodies:** what should their grade measure? Options: grade our C against the ROM
   bodies (per revision), or keep the libpp oracle and record that a retail image does not run it.
   This affects 5 bodies by default, and 7 with ECO7.
2. **Undeclared exported setters:** are `esp_wifi_internal_set_msdu_lifetime`,
   `esp_wifi_set_11b_tx_plcp` and `esp_wifi_tbtt_quick_wake_configure` public API for domain
   purposes? They are exported by libnet80211 and declared in no ESP-IDF header. The sweep did not
   call them.
3. **MAC descriptor registers** (`wDev_AppendRxBlocks` 0xe2/0xe8): which values may the
   last-descriptor and next-descriptor registers read?
4. (Withdrawn: `ppAddTimCount` was already in the batch 3 set.) **`g_mesh_is_started` lemma:** one short proof ("never written", the evidence above) would make
   these unreachable in domain: `pm_allow_tx` 0x18 onward, `rcReachRetryLimit` 0x9c/0xa4,
   `pm_tbtt_process` 0x14e and `lmacSetTxFrame` 0xa2/0xb2. Submit it for independent review?

## What overstates today's ledger

Several bodies' recorded `branch_coverage` counts arms reached only by out-of-domain fixture values.
The worst are `ppCalTxAMPDULength`, `ppProcTxSecFrame`, `lmacSetTxFrame`, `ppRxFragmentProc` and
`esf_buf_alloc_dynamic`. All of them are `partial`, so no `strong` claim depends on them. Lowering
the counts means labelling those cases beyond-domain, then adding in-domain cases where an arm is
reachable. That is the next piece of case work.

## Rulings received (2026-12-18)

1. ROM-bound bodies are graded against the pinned libpp body. Each body's ledger notes record that
   retail links the mask-ROM copy and discards the libpp body.
2. Exported but undeclared setters are not public API; a value only they set is in domain only
   through their real callers. Caller search (`reloc_graph.py` over all 17 C3 archives, plus ESP-IDF
   sources, examples and linker scripts and fragments):
   - `esp_wifi_internal_set_msdu_lifetime`: one caller, `ieee80211_mesh_quick_init` (libnet80211),
     reached by the mesh-root round. It passes `a0` = 512 (stored at `lmacConfMib+16`) and `a1` =
     768 or 1280 (stored at `lmacConfMib+8`). `lmacInit` stores 1024 at `+8`. So `+8` is in
     {768, 1024, 1280} and `+16` is 512 in domain.
   - `esp_wifi_set_11b_tx_plcp`: no caller anywhere, so `lmacConfMib+46` values only it sets are out
     of domain.
   - `esp_wifi_tbtt_quick_wake_configure`: no caller anywhere, so `g_pm+468` (tbtt_quick_wake) values
     only it sets are out of domain.
3. Hardware register values are unconstrained unless the C3 TRM documents a constraint, so
   `wDev_AppendRxBlocks` 0xe2/0xe8 need cases.
