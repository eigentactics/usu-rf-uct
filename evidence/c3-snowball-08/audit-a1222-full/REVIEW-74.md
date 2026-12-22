<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 74: a1222-scmesh c64e24d6, audit-a1222-full proofs

Reviewer: independent (review 74), 2026-12-22. Read-only on the branch. Work files are in
`~/scratch/review-74/`: `tools/mycheck.py` is an independent class-L finder, `tools/cg.py` a relocation
graph over all 17 pinned archives (`relocs.json`), `mut/` holds the planted-mutant test of classl.py,
and `sample30.txt` the hand sample. The 17 archives were hash-checked against
`sdk/c3-radio-archives.sha256`, and every IDF/lib submodule matches `sdk/esp-idf.lock`.

## Summary

| Item | Verdict |
|---|---|
| A. PROOF-class-L-log-level (306 sites / 124 bodies) | **REJECT as written** (premise 2 is false). **CHANGES** make the other 298 sites approvable. Details below. |
| A1. g_log_level writer and value (G_LOG_LEVEL.md) | APPROVE |
| A2. "non-public ⇒ runs only after esp_mesh_init" | REJECT: counterexamples in mesh_set_self_organized and mesh_set_router |
| A3. classl.py basic-block check | APPROVE (306/306 reproduced, 30/30 hand sample, 8/8 mutants rejected), with one note |
| B1. PROOF-sc_set_key-nonnull (0xa) | APPROVE |
| B2. PROOF-sc_add_bss-nonnull (0x0) | APPROVE |
| B3. PROOF-sc_ieee80211_data_extract-domain (10 sites) | APPROVE (note on F3's census scope) |
| B4. PROOF-KISS-state-invariants (0x6c, 0x13c, 0x21c, 0x3f8) | APPROVE (documentation fixes) |
| B5. PROOF-sc_recv_callback_broadcast-pure-callees (0x27c, 0x2b8, 0x464) | APPROVE |
| C1. PROOF-esp_mesh_nvs_operate-op (0x9a) | APPROVE |
| C2. PROOF-mesh_parse_conflict_roots_ie-nonnull (0x1e, 0x28) | APPROVE |
| C3. PROOF-mesh_send_process_flag-args (0x8, 0x14, 0x6a, 0x76) | APPROVE |
| C4. PROOF-esp_mesh_ps_duty_cycle_get_process-args (0x2a, 0x36, 0x48, 0x4e) | APPROVE (its scan text omits libpp, but the fact holds) |
| C5. PROOF-mesh_nwk_process_nvs_settings-backoff (screen fact 0..10) | Bound: APPROVE. Twin at 10: CONDITIONAL |
| C6. PROOF-mesh_nwk_process_ie_change-senders (screen fact) | APPROVE as a fail-closed screen. The Open item stays open and the fact must not support any one-way site. |
| C7. PROOF-mesh_get_subnet_nodes_list-args | Not approvable until P-39 closes (closure items below) |

## A. Class L

### A1. Writer and value: APPROVE

- **Definition.** `g_log_level` is defined in libcore `misc_nvs.o` as a 4-byte `.bss.g_log_level` section
  of its own (section 14). That section has no `.LANCHORn`; the member's anchors sit in sections
  16, 17, 20 and 21. No relocation in any of the 17 archives targets the section symbol.
- **Relocations.** All 968 relocations naming it are `symbol+0`: HI20, LO12_I and LO12_S only. There is
  no PCREL, no R_RISCV_32 and no addend.
  - All 500 LO12_I instructions are `lw`, so the address is never formed and never escapes.
  - The single LO12_S is `esp_wifi_internal_set_log_level`+0xa (an instruction of kind sw, after a branch when 7 < (unsigned) a0), in
    libnet80211 `ieee80211_api.o`.
- **Overlap.** The only way to overlap the word is an out-of-bounds store from a neighbouring object,
  which is retail UB.
- **ROM.** The ROM linker scripts don't name it.
- **The setter's callers.** No archive references `esp_wifi_internal_set_log_level`, so it is not
  address-taken either. IDF calls it once, at `wifi_init.c:142`, inside the static
  `esp_wifi_set_log_level`. That wrapper is called once, at `wifi_init.c:460` in `esp_wifi_init`, before
  `esp_wifi_init_internal`. The setter is declared only in `esp_private/wifi.h:766`.
- **The value.** Under the defaults `LOG_MAXIMUM_EQUALS_DEFAULT` and `LOG_DEFAULT_LEVEL_INFO`,
  `CONFIG_LOG_MAXIMUM_LEVEL` is 3, so `WIFI_LOG_INFO` = 3 is stored.

So the value is 0 before the first `esp_wifi_init` and 3 for ever after. This agrees with review 70.

### A2. Premise 2 ("non-public bodies run only after esp_mesh_init"): REJECT

I built the call/reference graph over all 17 archives (CALL plus every non-branch relocation; there are no
section-symbol references to text). From it I took every edge from an app-callable libmesh function
(the 85 "public" ones, all found in public headers) into the backward closure of the 124 bodies. That
gives 52 frontier edges. Most are gated:
- `g_is_mesh_inited` (mesh.o `.LANCHOR8`): set_config, set_id, set_type, set_parent, set_ie_crypto_*,
  start, stop, recv, recv_toDS;
- `g_is_mesh_started` (mesh.o `.LANCHOR0`): send, get_subnet_nodes_*, ps_get_duties, get_tx_pending,
  print_txQ_waiting;
- `g_mesh_is_root`: switch_channel, waive_root;
- esp_mesh_init's pre-init fault at +0x56 (an instruction of kind lw, [P-abort-PMP]).

Four edges have no init gate, and two of them are counterexamples:

1. **`esp_mesh_set_self_organized` → `mesh_set_self_organized` (site 0x80; infeasible arm 0xe6).**
   - The wrapper calls the body directly when `esp_mesh_is_nwk_inited()` is 0, which is the boot state
     (`.LANCHOR83` in `.bss`).
   - Construction: before `esp_wifi_init`, call `esp_mesh_set_self_organized(true, false)`.
     1. The body stores `g_mesh_self_organized`=1, sees `a1`=0 and goes to `.L59` (+0x76).
     2. It loads `g_log_level`=0, and a branch when 2 >= (unsigned) 0 is taken to 0xe6, the arm the proof calls infeasible.
   - No adapter is touched before the branch.
   - IDF documents no precondition: the `@attention` only says it is "used to dynamically modify whether
     to enable the self organizing". Under the 12-18/12-19 rulings and review 70 ({0,3} for
     app-reachable code before init), this is an in-domain witness.
2. **`esp_mesh_set_router` → `mesh_set_router` (sites 0xb4 and 0x13a; infeasible arm 0x1a).**
   - Same `!esp_mesh_is_nwk_inited()` shape (+0x72 → +0x7c).
   - 0xb4: before init, call it with `ssid_len` 0 and an all-zero BSSID, which equals `MESH_ZERO_ADDR`,
     a `.bss` object in mesh_io.o. Then +0x8e falls through, the memcmp at +0xa0 matches, +0xae loads
     level 0, and a branch when 2 >= (unsigned) 0 is taken to 0x1a.
   - 0x13a: a password of length 1..7 reaches 0x13a the same way.
   - This is a counterexample unless the coordinator rules that `esp_mesh_set_router`'s `@attention`
     ("used to dynamically modify the router configuration after mesh is configured") is a documented
     precondition. **Ruling needed.** If it is ruled a precondition, the proof must cite it.
   - 0x16 (a0 NULL) is not reached this way, because the wrapper returns at +0x8 on NULL. It survives,
     but on an argument fact, not on premise 2.
3. **`esp_mesh_set_group_id` → `esp_mesh_insert_group_addr` (0x1c, 0xfe) and `esp_mesh_delete_group_id`
   → `esp_mesh_delete_group_addr` (0x24, 0xaa).** These have no gate at all, and the bodies do run before
   init. Their class-L sites are the NULL-argument arms, however. The wrappers pass a0 = `&.LANCHOR45`
   (the group table) and a1 = `addr + 6*i` with `addr` checked non-NULL; an array wrapping through 0 is
   not an object. So the sites are infeasible, but by a per-site argument fact, not by premise 2.

The forward closure of these four bodies reaches no other class-L body (callees are memcmp, memcpy,
memset, strnlen, esp_mesh_set_router_bssid, esp_mesh_clear_parent and the others). No other archive
calls into the closure, and the IDF sources name none of the 206 closure functions; one `is_mesh_child`
hit in esp_wifi_types_generic.h is a struct field. Timer-table callbacks (`.data.mesh_timer_info`) and
task mains are armed only by init/start.

**Required changes.**
- (a) Remove `mesh_set_self_organized` 0x80 from classl-sites.json. It is an in-domain both-ways
  candidate: add a pre-init case.
- (b) Remove `mesh_set_router` 0xb4 and 0x13a, or keep them only with a coordinator ruling on the
  `@attention` text, cited in the proof.
- (c) Restate premise 2 as a checked property:
  - list the frontier edges (public → internal) with the gate that dominates each call;
  - make the classifier treat "non-public" as "every app-callable path passes an init gate", not as
    "not marked public in w5x_caller_args";
  - give mesh_set_router 0x16 and the four group sites their argument fact.
- (d) In "Effect", drop `mesh_set_router` from the 38 bodies.
- (e) Five of the 124 bodies have no reference in any archive or in IDF: esp_mesh_ap_list_clear_invalid,
  esp_mesh_get_root_addr, mesh_flush_upstream_packets, mesh_select_parent_limit_layer2_cap and
  mesh_select_parent_try_layer. Report them in the no-c3-caller column (12-22 a1222-hold revision);
  three of them are in the 38-body list.

With (a)–(c), the remaining 298 sites are approvable: I found no other app-callable pre-init path to
them. This rests on the reviewed premise that `g_is_mesh_inited` and `g_is_mesh_started` become nonzero
only through esp_mesh_init/start (review 40 item 5) and on the [P-abort-PMP] fault at esp_mesh_init+0x56.

### A3. Block-local check: APPROVE (with a note)

- **Independent re-derivation.** `tools/mycheck.py` uses forward symbolic evaluation per basic block.
  Leaders are every symbol including `.L*`, every branch target, and every instruction after a control
  transfer. It finds exactly the 306 sites in the 124 bodies, with identical feasible/infeasible
  directions, and no extra block-local site in those bodies.
- **Hand sample of 30** (random seed 74, `sample30.txt`).
  - In all 30, the instruction of kind lw, the instruction of kind li and the branch sit in one block with no label or call
    between them, and the direction is right: a branch when 2 >= (unsigned) lvl and a branch when 2 < (unsigned) lvl both resolve with lvl = 3.
  - Examples: mesh_connect_to_candidate 0x352 (`bltu`, feasible = taken 0x1fa), mesh_update_route_table
    0x128 (s2/a5 operands), mesh_nwk_task_main 0x17b8.
- **Mutation.** I assembled eight planted functions into an archive (`mut/m.s`) with a positive control
  and ran classl.py on it. The control (same block) is listed, with the correct direction. All eight
  mutants are rejected:
  1. load in another block behind a branch;
  2. a call between the load and the site;
  3. a load that reaches the site past a loop-head label;
  4. the loaded register clobbered before the site;
  5. a load from `g_log_level+4`;
  6. an indirect an indirect call between;
  7. a jump-table label (`.rodata` `.word .L`) between;
  8. an `lbu` load.

  My checker gives the same result.
- **Note.** classl.py doesn't check that the `lw`'s base register holds `%hi(g_log_level)`. At 31 sites
  the `lui` is in an earlier block: callee-saved s2/s3/s5/s6/s7/s9, or a5 across a branch.
  - I traced the only suspicious one by hand: mesh_nwk_task_main 0x2f06, where the linear-previous
    the upper-address load into a5 is `g_mesh_ie+0x1f`. But `.L3326` (0x2f00) is reached only from 0x2dec, after
    the upper-address load of g_log_level into a5 at 0x2de8.
  - This is the usual HI20/LO12 pairing, but the proof's wording ("defined in the same basic block by an
    `lw` carrying LO12_I g_log_level") should say the base pairing is assumed, or the tool should check it.

## B. libsmartconfig

### B1. sc_set_key 0xa: APPROVE
- The only reference is the CALL at esp_smartconfig_start_local+0x278.
- s2 = cfg from +0x62 and is unwritten until +0x264.
- `.L316` is reached only from +0x222.
- sc_aes_crypt_init only memsets its own static.
- A reload race on cfg is W-APP-RACE.

### B2. sc_add_bss 0x0: APPROVE
- The two CALLs are at sc_wifi_scan_done+0xb8 and +0xf2.
- `.L173` is entered only by a branch when s0 is non-zero (+0x104).
- The `.L170`/`.L171` loop (memcmp only) and the path to +0xf2 don't write s0.

### B3. sc_ieee80211_data_extract: APPROVE
- **F1 (length).** sc_pack_handle +0x2c..+0x3c gives a5 in [127, 1200], so the length is in [123, 1196].
  sc_sniffer_cb and sc_recv_callback pass a1 through unchanged. The header is at most 36 bytes
  (30 + 6 on the order path at +0x1c8).
- **F2 (frame).** sc_pack_handle loads `44(a0)` before the call.
- **The six dependent sites** (0xf2..0x12c): no branch from outside [0xea, 0x12c] enters that range.
- **F3 (cipher byte).**
  - My displacement census reproduces the proof's list exactly: sc_add_bss +0xd6 (`sh` 0x101), +0x11e
    and +0x12e.
  - `.rodata.CSWTCH.657` (sc_esptouch_v2.o) is 00 01 01 02 03 04, and 255 otherwise.
  - pAPListHead is defined only in sc_sniffer.o, and its anchor uses are init, free and scan_done.
  - **Note.** The census covers fixed-displacement stores, plus memcpy only in sc_add_bss. It does not
    cover mem*/str* calls whose destination is a node-derived pointer in other functions. I spot-checked
    the node users (sc_recv_completed's node pointer is a memcpy source, KISS/TOUCH destinations are their
    own objects) and found no counterexample. Same method as review 32's approved SnifGlob+20 fact.
    Recommend adding one sentence covering mem* destinations.

### B4. KISS state invariants: APPROVE
- **Census.** Every store with an overlapping offset in sc_airkiss.o (any base other than sp) matches the
  proof's list, except four it omits:
  - KISS_Find_channel_trans +0x250 and +0x254 (`sb` 28/26) go through `*pAKGuideGlob` (s5 = `.LANCHOR0`),
    the guide object;
  - KISS_Find_channel_end +0x27e and KISS_Find_channel_direct +0x2b6 store to `g_channel_timer_init`.

  None of them is the state object. Fix the sentence "the only hits are listed".
- **Indexed stores.** The only base-register stores outside s0/sp in the decoder are KISS_Get_sequ_data
  +0x1e0..0x1f8 and +0x4aa..0x4c2, at s0 + 90..93 + 4·idx (idx ≥ 0). They don't overlap.
- **The SSID copy.** The copy into +35 is strlen-bounded, not fixed. It still stays below +67:
  - +0x5fc requires strlen(node+51) == S[26]-S[78]-1 ≤ 32;
  - +67 is never written, so the memset at +0x642 is bounded too.

  State this in the proof.
- **L1–L5.**
  - The region 0x582–0x848 of KISS_Deal_with_ht20 is entered only by fall-through from +0x57e.
  - The Init callers store state 1 on a straight path, and the direct NULL case faults at +0x184.
  - S[18] and S[88] are loaded once at Get_sequ_data entry (+0x2c/+0x30) and never written there.
  - The S[28]/S[88] store pairs are as stated.
  - L3's bound and L5's arithmetic check out.

### B5. sc_recv_callback_broadcast: APPROVE
- **Callees.** sc_data_frame and sc_get_data_index are as stated. For every u16 x the index is in 1..8,
  because t & 0xff < 16 clears bit 4 of t.
- **The record.** record+20 (`seqz(fc1&3 - 1)`, data_extract +0x1b6) is in {0, 1}, so rows 0 and 1
  cover bytes 0..39.
- **Row-byte-1 writers.** Among stores covering offsets 1 and 21, the only g_config_data row writer is
  sc_is_sync_frame +0xd2. The others hit fixed symbols (SnifGlob, lock_type, `.LANCHOR1` in
  sc_listen_next_channel) or other objects.
- **sc_pkg_save.** Its `sh` at a0 is called with destinations base + 4·(9·slot + idx + 634) and
  base + 4·(s11+10)+…, both ≥ 44, past the row region.
- **s1.** s1 = record+2 is unwritten from +0x5c to +0x27c.

## C. libmesh

### C1. esp_mesh_nvs_operate 0x9a: APPROVE
- There are four CALLs, all in mesh_config.o, each storing a constant 1/3/2/0 to sp+8 right before the
  call.
- esp_mesh_get_storage (libnet80211) only reads `g_ic+0x215`.
- The body reads 0(s1) only.

### C2. mesh_parse_conflict_roots_ie 0x1e, 0x28: APPROVE
- The only caller checks a0, a1 and a2.
- The callee's a0 is s2 = caller a0, and its a2 is s1 = caller a1, both non-NULL; s-registers are
  preserved.

### C3. mesh_send_process_flag: APPROVE
- **Context.** esp_mesh_create_context returns 0, or s0 with `*(s0)` ≠ 0.
- **esp_mesh_send.** Every path to +0x1dc passes the s7 masked with 14; then a branch when it is zero at +0x118/+0x11c. The only
  entries into (0x11c, 0x1dc] are 0x3e0, 0x148 (→0x3e2) and 0x3f4, all downstream of 0x11e. s7 is not
  rewritten before the call; +0x23a lies only after it.
- **esp_mesh_send_mgmt.** All paths to +0x1a0 pass s4 OR-ed with 0x101a or s4 OR-ed with 0x1012.

### C4. esp_mesh_ps_duty_cycle_get_process: APPROVE
- **The slot.** The one reference is esp_mesh_quick_funcs_init (slot +0x98). Every `esp_mesh_quick_funcs`
  reader in libnet80211 and libpp uses other slots:
  - libpp reads +0x78, +0x80, +0x84, +0x88, +0x8c and +0x94;
  - its an instruction of kind lw loads use non-table bases.

  The proof names only libnet80211; add libpp to the text. I did not re-check the ROM part (ROM ELFs not
  loaded).
- **The senders.** The three senders store (0, sp), (0, sp) and (sp+15, 0) at msg+12/+20, as stated.

### C5. mesh_nwk_process_nvs_settings backoff: bound APPROVE, twin-at-10 CONDITIONAL
- **The bound holds.** `.bss.s_history_root_backoff` (sec 390) has only the `.LANCHOR55` symbol and 10
  addend-0 relocations, matching the stated loads and stores. The +0x6a address formation is used only
  locally for +0x6e/+0x78. The single call chain runs nwk_task → parent_select → nvs_settings.
- **Condition for the twin.** Under the 12-19 consistency rule, the twin's value 10 needs a reachability
  argument: ten calls that pass +0x4a..+0x66 with no esp_mesh_parent_select pass through `.L2967`
  (+0x738/+0x744). `.L2967` is reached from +0x310, +0x8b2 (via +0x734 fall-through), +0x920 and +0x924.
  Show a path for repeated parent-select calls that avoids those edges. Otherwise use only values shown
  reachable.

### C6. mesh_nwk_process_ie_change senders: APPROVE as a fail-closed screen fact
- **Senders of 54.** A backward a0 scan of all 24 `wifi_mesh_event_post` calls finds id 54 only at
  `_mesh_set_flag_roots_found`+0x98 and `esp_mesh_monitor_parent_ie`+0x1b6/+0x354, as stated.
  WIFI_EVENT_MAX is 53, so no IDF Wi-Fi event collides.
- **App posting.** An app posting 54 is out of domain (12-22 ruling).
- **What stays open.** The Open item (callees handed sp+616 that could store id 20) is the P-39 shape.
  The fact may label cases and seed sender-shaped twins. It must not be cited to make any site one-way
  until that store-through-argument census is done.

### C7. mesh_get_subnet_nodes_list (P-39 open): what closes it

The three review-70 items in `audit-a1222/libmesh/PROOF-mesh_get_subnet_nodes_num-nonnull.md` §3a,
applied to type-3 records with +4, +8 and +12 all nonzero:
1. A transitive, anchor-aware store-through-argument census of every callee handed
   `mesh_nwk_task_main`'s sp+616 and `esp_mesh_nwk_task_init`'s sp+72. It must show that none stores
   id 39 at +0, or that any such store carries a type ≠ 3, or a type 3 with nonzero +4/+8/+12.
2. Every enqueue path to the nwk queue: handle loads and anchors, adapter `_queue_send*` uses, no escape
   of the handle, and no public declaration that posts to the queue.
3. The receive side in mesh_nwk_task_main: a failed or aborted receive does not hand a stale or partly
   written sp+432.. buffer to `mesh_nwk_io_process`, and no handler writes the record between the
   receive and the type-3 dispatch.

§1–§2 of the nodes_list proof (the wrapper's checks, then its tail call or the type-3 record) check out.
