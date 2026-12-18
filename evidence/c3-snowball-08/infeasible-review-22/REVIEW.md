<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 22: two libmesh one-way sites (independent reviewer)

Archive `~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libmesh.a`, sha256
`5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70` (checked). Domain: after
`esp_wifi_init()` == ESP_OK with defaults; concurrency/deinit races, allocation failure, queue-full,
`esp_mesh_*` APIs declared in `esp_mesh.h`, and arbitrary peer frames.

| site | claimed-infeasible arm | verdict |
|---|---|---|
| mesh_nwk_io_process +0x6e `bltu a4(12),a5` | taken (subtype > 12) | **APPROVED** |
| mesh_set_router +0xa `bnez a0` | NULL | **APPROVED** |

mesh_add_invalid_rc (PROOFS.md site 3) was out of scope and was not reviewed.

## Method

I worked blind first. My verdicts were recorded in `reviewer/verdicts-before-proofs.txt` before I
opened `proofs/`. I extracted the archive (member names are unique) and disassembled each body with
`riscv32-esp-elf-objdump -dr --no-show-raw-insn`. I enumerated references from the relocations with
an awk filter that ignores the relocation type, so CALL, CALL_PLT, HI/LO and 32-bit relocations all
count. I resolved jump tables from their `.rela.rodata.*` entries. I did not reuse the review-07/16
tools. I wrote `reviewer/tools/sitecheck.py`, a backward constant scan that fails closed, and checked
it against a planted control. I resolved every site it left UNRESOLVED by hand.

### Delivery chain (site 1)
- `mesh_nwk_io_process` has exactly one reference, the call at `mesh_nwk_task_main+0x3392` in
  `.L3091`. Its argument is a0 = sp+436, which is the received message + 4.
- `.L3091` is referenced only by `.rodata.mesh_nwk_task_main` +0x98, which is entry 38 of the
  44-entry table. The table is indexed by `type-1` with the bound `bltu 43`, so only type 39 reaches
  it. No branch relocation targets `.L3091`, and the instruction before it is `j .L3084`.
- The receive at +0x15c..0x162 is `osi+116(*(&mesh_nwk_mbox), sp+432, -1)`. The mbox is created by
  `esp_mesh_create_mbox(&mesh_nwk_mbox, 96, 184)` → `osi+92(96, 184)`, so each item is 184 bytes
  and lands in [432, 616).
- The receive-to-dispatch path (+0x164..+0x244) contains no frame stores. The type-45 branch stores
  only to the global `.LANCHOR83` and exits.
- `mesh_nwk_mbox` (`.bss.mesh_nwk_mbox`, `.LANCHOR64`) is referenced only by:
  - `esp_mesh_nwk_task_init`, which creates it;
  - `mesh_nwk_task_deinit`, which frees it;
  - `esp_mesh_push_to_nwk_queue`, which sends with osi+112 for type 39 and osi+108 otherwise,
    timeout 0;
  - `mesh_nwk_task_main`, which keeps `&mbox` in frame slot 116.
- The handle is never stored anywhere else. Queue-full and allocation failure only drop messages.
- Deinit pushes type 45 and waits for the task's stop bit before it frees the queue.
- `esp_mesh_push_to_nwk_queue`, `mesh_set_io_process` and `mesh_set_router` are not referenced in any
  other pinned esp32c3 archive or ROM ELF, and none of them is declared in an ESP-IDF header.

### Message types (all 41 push sites)
- The 26 sites that `sitecheck.py` resolves all store constants, and none of them stores 39. See
  `reviewer/sitecheck-real.txt`.
- I resolved the other 15 by hand:
  - `mesh_set_io_process` stores **39** at +0x9c..+0xa6. It then copies 20 bytes from the caller's
    struct to msg+4 and memsets 160 bytes from msg+24.
  - `esp_mesh_nwk_task_init` starts at 48 and then calls `mesh_process_parent_organized`, which gives
    6, 43 or 36. It pushes only if the type is not 48.
  - The `mesh_wifi_event_cb` join stores are 1|3|4|7|12, 10, 30 or `s1-29` with s1 ∈ {56,57,58}
    (that is, 27..29), 40|44, and further constants.
  - The `mesh_nwk_task_main` follow-up buffer is covered in the next subsection.
  - The rest are straight-line constants behind a label or a call that does not touch the slot:
    root_switch 34/32, announce/routing_table 19, rxseqno 18, refresh/rtable_ack 19,
    tx_task_main 37, look_for_network 43.
- Peer-frame bytes reach only msg+4 and above.

### Follow-up buffer sp+616 [616, 800)
- It is reset to 48 at +0x13a on every iteration and pushed at +0x2be only if its type is not 48.
- Direct stores to its type word are 48, 6, 32, 8, **17 (+0x10a4)**, 34, 33.
- +0x30d4 stores a non-constant a2, but both successors of the call that follows it reach
  `.L3339`, which stores 48 at +0x3144 before any push.
- Of the callees that receive sp+616:
  - These store constants: no_parent → allow_switch (6/43), scan_request 32, scan_done (s3 = 32, or
    43), ie_change 31/26, yield_roots_announce/monitor 26, root_/node_process_disconnect 6,
    look_for_network 6 → parent_organized 6/43/36, reselect 43.
  - leaf, check_layer, conflict_discnx and send_rmv_announcement only test it for NULL;
    send_rmv_announcement overwrites a2 before its only use.
  - vote_done never reads its a1.
  - scan_done_vote receives sp+620, which is payload only.

### Subtypes (site 1) and router pointer (site 2)
- `mesh_set_io_process` has 13 direct calls and no other references. Their subtypes are 1, 2, 3, 4,
  5, 6, 7, 8, 9, 10, 11, 12 and 0. Each is a `li`/`sw` (or `sw zero`) to the struct's word 0,
  immediately before the call.
- `mesh_set_router` has 2 direct calls and no other references:
  - `esp_mesh_set_router+0x7e` passes s0. s0 is set at `.L623`, which is reached only by
    `bnez a0` at +0x8.
  - `mesh_nwk_io_process+0x190`, the subtype-9 arm, passes `lw 4(msg+4)`.
- The only producer of subtype 9 is `esp_mesh_set_router+0xa0..a6`, which stores 9 and the same
  non-NULL s0 at struct+4.

## Control
`reviewer/control/plant.S` builds `plant.o` with four planted call sites:
- push of type 39 with subtype 13;
- `mesh_set_io_process` with subtype 13;
- `mesh_set_io_process` with subtype 9 and a NULL pointer;
- `mesh_set_router(NULL)`.

`sitecheck.py` flags all four as TYPE39 SUBTYPE>12, SUBTYPE>12, NULL-ROUTER and NULL-ROUTER (see
`control/control-output.txt`). The relocation enumeration lists all four.

The control also caught a real defect in my first `sitecheck.py`. It matched only `R_RISCV_CALL`,
so the CALL_PLT plants were invisible to it. I fixed this. The retail objects use `R_RISCV_CALL`
only, my relocation enumeration never depended on the type, and the retail output was the same
before and after the fix.

## Comparison with proofs/ (read after my verdicts)
Agreement:
- the mbox users;
- the only sender;
- 41 push sites;
- `mesh_set_io_process` as the only producer of type 39;
- 13 callers with subtypes 0..12;
- jump-table entry 38 → `.L3091`;
- the 184-byte item;
- both `mesh_set_router` callers.

I sampled 16 rows of `overflow-closure.md` and `followup-616.txt` by hand. All held:
- `mesh_nwk_remove_conflict_roots`: i < 10, stores at 7i+1 and 0.
- `mesh_nwk_add_conflict_roots`: s5 = 10 is a constant, so the highest offset is 71 → sp+431.
- `mesh_nwk_process_yield_roots_monitor`: i < 10.
- `esp_mesh_scan_done` a1: offsets 0 and 1 only (+0x5b8, +0x5c0).
- `esp_wifi_get_mode`: sp+204.
- memset sp+260/44.
- memcpy sp+309/8, sp+312/6, sp+224/12, sp+240/6 and sp+308/6.
- `osi+116` receive into [432, 616).
- `esp_mesh_nwk_redundant_route`: its only store is to `g_mesh_conn`.
- `esp_mesh_send_event_internal` = `esp_event_post` (mesh_event.c:20-23).
- `esp_mesh_set_router_bssid` → `wifi_mesh_router_bssid_set_progress`: a 6-byte memcpy read
  (libnet80211).
- `esp_mesh_send_rmv_announcement`: a2 is only tested for NULL.

The closure of stack objects below 432 (the conflict-roots table, the sp+208/192/204 objects, and
the `%n` argument) is the author's. I checked it only by those samples. I had independently
checked only the callees that receive frame pointers at sp+432 and above, plus every frame
memcpy/memset.

Disagreements and gaps. None changes either verdict.
1. `push-sites-msgtype.txt`'s STORE list for slot 616 leaves out **+0x10a4 (`li 17`)**. That store
   reaches `.L3084` and the push. `PROOFS.md` §2 says every store to the follow-up type word is in
   {6, 26, 31, 32, 36, 43}, which is wrong in the other direction: the direct stores also include
   8, 17, 33, 34 and 48. Both statements need correcting, but none of these values is 39.
2. Neither proof file mentions the non-constant store at +0x30d4 (`sw a2,616(sp)`). It is killed by
   +0x3144 on every path, but the proof should state that.
3. My own pre-proof note described every `mesh_wifi_event_cb` type store as a `li` constant. That
   was imprecise: the +0x3a6 join includes `addi a5,s1,-29`. With s1 ∈ {56,57,58} from table
   `.L2657` entries 1..4, this gives 27..29, which matches the author's "27..30".

## Assumptions
- Memory safety holds elsewhere in the image. A wild write could forge any queue item.
- Public APIs are called with arguments valid for their contract. For example, a user buffer
  passed to `esp_mesh_get_subnet_nodes_list` must not alias the network task's stack.
- `esp_mesh_push_to_nwk_queue` is not callable by application code, because no header declares it.

## Files
- `reviewer/verdicts-before-proofs.txt`
- `reviewer/tools/sitecheck.py` and `reviewer/tools/win.sh`
- `reviewer/sitecheck-real.txt` (`sitecheck-real2.txt` is the output after the fix; it is
  identical)
- `reviewer/control/`
- `reviewer/work/` (extracted objects, disassembly)
