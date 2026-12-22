<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 68: pt-apply proofs (claude/pt-apply 2148b0ac)

Copied from the reviewer's verdict, unchanged except: the build-host name and scratch paths, and one
held body's name in the second pass (replaced by a count).

Reviewer: independent (review 68), 2026-12-22. Read-only on the repo. All checks were re-derived against
pinned ESP-IDF v6.1.1 (`~/esp/esp-idf`, `git describe` = v6.1.1; all 17 archive hashes OK), esp-rom-elfs
20260528 (rev0/rev3/rev101), and the retail default image `local/cumulative-check/retail/c3_diagnostic.elf`.
The scans were light (seconds, under 1 GB), so they ran on a local machine. The reviewer's tools and outputs stayed in its scratch directory; the ones adopted are romflow.py and datawords.py here, with controls/.

| Proof | Verdict |
|---|---|
| 1. PROOF-esc-free.md (`free_bss_info` 0x54, Lemma F) | **CHANGES** (minor: the window wording) |
| 2. PROOF-esc-crypto_encap.md (`ieee80211_crypto_encap` 0x72) | **CHANGES** (the result holds, but it analyses a body that the default image discards) |
| 3. PROOF-mbn-gic16.md (nine `g_ic`+16 re-tests) | **CHANGES** (the window is verified, but romgic.py is unsound and the census scope is incomplete) |
| Premise E of PROOF-wcp-gic116 | **not closed**: 81/81 flash rows classed once 1–2 are fixed, but some escape rows were never enumerated |

## 1. PROOF-esc-free.md: CHANGES

Verified:
- Slot 176 `._free = free` (esp_adapter.c:626). `free` calls `heap_caps_free` (esp_libc/src/heap.c:32-35).
  `heap_caps_free` matches lines 64-89, and `__assert_func` is present in the linked body.
- Assertions are enabled by default: `COMPILER_OPTIMIZATION_ASSERTION_LEVEL` defaults to
  `..._ASSERTIONS_ENABLE` (top-level Kconfig:462-464), so the assert is not compiled out.
- Layout: `.dram0.bss` lies between `.dram0.data_start` (`_data_start`) and `.dram0.heap_start`
  (`_heap_start`) in ld.dram.sections / ld.heap.sections. The `.dram1.*` "high" sections exist only
  under `CONFIG_ESP32P4_SELECTS_REV_LESS_V3`. The net80211 linker.lf moves `.bss` only under
  `ESP_ALLOW_BSS_SEG_EXTERNAL_MEMORY`, which needs PSRAM, so it cannot apply on C3.
  `SOC_RESERVE_MEMORY_REGION(_data_start,_heap_start,dram_data)` is at memory_layout.c:94.
- Concrete ELF check (`heapcheck.py`): this reads `soc_memory_regions` and the
  `soc_reserved_memory_region_*` entries from the retail ELF and subtracts the reservations.
  - g_ic is at 0x3fc9a448 (760 bytes). It is outside every heap region (the heaps start at
    0x3fca5240, which is `_heap_start`).
  - **Mutation control:** dropping the dram_data reservation gives "INSIDE HEAP [0x3fc93800,
    0x3fca0000)". So the check is sensitive.
- `MULTI_HEAP_REMOVE_BLOCK_OWNER_OFFSET` is the identity without `CONFIG_HEAP_TASK_TRACKING` (default
  off). The proof should say so, since otherwise `find_containing_heap` would see `ptr-4`.
- In-domain `heap_caps_add_region` callers on C3: `esp_bt_mem_release` /
  `esp_bt_controller_mem_release` add only BT `SURROUND(bt_bss / bt_controller_bss / ...)` ranges and
  ROM BT ranges. None of these contains g_ic. Worth one sentence, since the proof treats any
  add_region over static memory as UB, and these ESP-IDF calls are in the BT domain.

Required change:
- Lemma F says "for any p". That is not true for a heap pointer that is not the start of a live
  block (an interior or stale pointer).
  - `assert_valid_block` only checks that the pointer lies in the pool.
  - `tlsf_free` then follows the fake header's size to `block_next`, and writes `prev_phys_block`
    and merges there, possibly outside the heap and into `.bss`.
  - That free is C UB, but W-HEAP as written covers only "executions after a heap metadata
    corruption", not the invalid free itself. A double free is A-LIVE.
  - Fix: restate Lemma F as "for p inside `g_ic`: abort; for p a live block start: heap-only writes".
    Name the window as "free of a pointer that is not a live allocation's start (C UB), or after heap
    metadata corruption", or cite A-LIVE plus that clause.
- With that change: **APPROVE**. Class F settles the row.

## 2. PROOF-esc-crypto_encap.md: CHANGES

Verified:
- **Descriptor census (addend-aware).** `datawords.py` resolves every `R_RISCV_32` in an allocated
  non-exec section to the containing function. Both symbol+addend and section-symbol+addend are
  handled. Over the 17 archives (4,815 data words):
  - Exactly 5 words resolve to `*encap*` names: `.data.{ccmp,tkip,wep,gcmp,sms4}` +0x10. Each has
    `*_decap` at +0x14. No other data word names these descriptors.
  - In-object, `.LANCHOR0` of each descriptor is used only by that object's own encap function, and
    only for a load of word +4.
  - External code references (HI20/LO12_I) occur in ppInstallKey, esp_wifi_set_ap_key_internal,
    sta_recv_mgmt, hostap_*, and libespnow mt_set_lmk. Spot-checked: these store the descriptor
    address into key+160, or read it. None stores into a descriptor.
- **Mutation control (census).** A section-symbol word `.word .text+4` → `bar_encap` was added to a
  copy of libnet80211.a. `datawords.py` reports it. The proof's own reproduce command
  (`readelf -rW | grep R_RISCV_32 | grep '(ccmp|…)_(en|de)cap'`) prints `.text + 4` and **would miss
  it**. The result is right, but the stated method is not anchor/addend-aware. Replace it.
- **ROM.** rev3 and rev101 contain no cipher descriptors.
  - No ROM data word equals the address of any ROM function named encap/decap/crypt/cipher.
  - The only hits are BLE handler tables and `s_encap_amsdu_func`.
  - The ROM has no cipher encap functions.
  - None of the five names is bound by any esp32c3.rom*.ld.
- **Callee stores.** Whole-function objdump plus a flow-sensitive a0-tracker (`a0flow.py`) were run
  on all five encap functions.
  - The only stores through a0-derived bases are key+152 and key+156 (words). There is no store of
    an a0-derived value and no call with a0-derived arguments.
  - sms4's only call is `memcpy(frame+10, .LC0, 8)`.
  - Every other store goes through a1 (the eb), through `*(a1+4)`, or through the new data pointer.
  - This matches §2.
- **Mutation control (stores).** A mutant encap was given `sw a0,8(a1)` (retain) and
  `sw zero,-532(a0)` (= key−404, i.e. g_ic+16 when key = g_ic+420). The tracker reports
  "stores key value" and "key+-404".

Required change:
- **The flash body is not the code that runs.** `esp32c3.rom.ld:907` binds
  `ieee80211_crypto_encap = 0x40001898;` unconditionally (decap at :908 is commented). In the retail
  default image the symbol is `A 0x40001898`, and the flash `.text.ieee80211_crypto_encap` appears
  under "Discarded input sections" in the map.
  - So the escape that runs is the jalr in the **ROM rev3 body** (0x400458fa; rev101 0x40047574 under
    the non-default rev-101 Kconfig).
  - I read both ROM bodies. Each loads `key = *(g_ic + 320 + 4·idx)`, then jumps through
    `key->+160->+16` with a0 = key. That is the same slot, so the same five callees and the same
    lemma apply.
  - In rev101, a4 = g_ic is also live at that jalr. All five encaps write a4 before reading it (NL).
  - The proof (and the ESCAPES-gic row) must say this. The row should be re-anchored to, or
    supplemented by, the ROM rev3 body. Premise C applies unchanged.
- Replace the reproduce grep with an addend-aware census (or cite one).
- With those changes: **APPROVE**. Class W stands.

## 3. PROOF-mbn-gic16.md: CHANGES

Verified (body and window):
- In the `wl_cnx.o` disassembly:
  - s0 = &g_ic (0x4/0x2a); s1 = `*(a0)` (0x10). The 0xe load and the 0x18 `bne` return hold as
    stated.
  - The re-loads are at 0x80, 0xc0, 0xee and 0x14e. All nine site/arm claims check, including 0x10a
    (reachable with equality via 0x126) and 0xd0 (fall-through of 0xc6 only).
  - The only call in W is 0x66. The `sw 324(s1)` stores are at 0x7a and 0xe8. Each byte store is
    followed by the return.
- Callee closure, from the retail ELF (all flash; none bound to ROM; `memcmp` is linked at
  0x40387cc8):
  - All stores are to sp only.
  - `get_channel_max_bandwidth` reaches `wifi_log` only on `beqz a1`.
  - `ieee80211_is_40mhz_valid_bw` calls it only after `ieee80211_get_regdomain` returns non-NULL.
- Writer roots: `wifi_create_sta`, `wifi_destroy_sta` and `wifi_init_process` have no data-word
  (address-taken) references in any esp_wifi archive (addend-aware scan). Calls and the IPC
  HI20/LO12 pair only.

Required changes:
1. **romgic.py is unsound.**
   - *Missing access form:* it recognises a g_ic_ptr access only as `lui r,0x3fce0` + `lw x,-1952(r)`.
     It misses `addi r,r,-1952` + `lw x,0(r)`.
   - *Stale lui register:* it never checks that r still holds the lui value at the load.
   - *Folded offsets:* it inspects only stores whose immediate is in [LO,HI], so a store whose
     offset was folded into an `addi` is missed.
   - Flow-sensitive re-check (`romflow2.py`: CFG forward analysis of &g_ic_ptr+k / g_ic+k, with
     kills and call clobbers): **18/18/17** ROM functions derive g_ic in rev0/rev3/rev101, against
     romgic's 13/13/17.
   - Missed in rev0 and rev3: `ieee80211_output_pending_eb`, `ieee80211_output_process`,
     `ieee80211_encap_esfbuf`, `ieee80211_ampdu_start_age_timer`, `wifi_rf_phy_enable`.
   - Missed in rev101: `ieee80211_ampdu_start_age_timer`.
   - False positive in rev101: `r_sch_arb_insert`. Its `lw a5,-1952(a5)` has
     a5 = `r_ip_funcs_p` + 0x1000. romgic attributes the load to g_ic_ptr because a5 was a lui
     register earlier in the function. This is the same family as the ptsto `load_rom` bug: the value
     is lost and the name is kept.
   - The project's own ROM positive (globals/README: the ROM `wifi_rf_phy_enable` store to g_ic+582)
     **fails** under romgic for rev0 and rev3. romgic also misses `ieee80211_ampdu_start_age_timer`'s
     store to g_ic+583 in all revisions. romflow2 finds both.
   - **Control (as requested).** On a synthetic ROM-style listing (`ctl/romgic-control.s`):
     - romgic **finds** `lui a5,0x3fce0; lw a5,-1952(a5); sw a4,16(a5)`.
     - romgic **misses** the addi form and the `addi a5,a5,16; sw a4,0(a5)` form.
     - romgic **misclassifies** a different-global negative as `gicptr`.
     - romflow2 finds all three positives and rejects the negative.
   - Outcome for +16..19: romflow2 finds **no** store to g_ic+16..19 in any revision. The 113..119
     control is also empty, so PROOF-wcp-gic116 §3's conclusion survives.
   - Still required: rom-gic16.txt and the "13, 13 and 17" counts are wrong, here and in
     PROOF-wcp-gic116 §3. Replace romgic with a flow-sensitive tool and the addi-form and +582
     controls, then regenerate.
2. **The census scope omits other archives.**
   - Direct `g_ic` references exist outside libnet80211: libpp `pm_tx_null_data_done_process` 0xdc
     (reads +16), libpp `trc_update_ifx_phy_mode` 0xc/0x46 (reads +468), and libespnow
     `mt_set_peer_rate_config` 0x36 (reads +16/+20).
   - None writes g_ic. One is an escape: `mt_set_peer_rate_config` 0x52 calls
     `chm_get_current_channel` (no parameters) with a5 = g_ic live, i.e. NL.
   - The proof must state the 17-archive scope and list these.
3. **ROM-originated escapes are not in premise E.**
   - §2 assigns "a ROM callee that receives a g_ic address" to premise E. But ESCAPES-gic's 81 rows
     come from the flash census only, so ROM-originated rows are never enumerated.
   - romflow3 (rev3, default): g_ic-derived registers reach calls in 8 ROM functions:
     - `ieee80211_output_pending_eb`: a3 = g_ic+420 into a `pp_wdev_funcs`+172 slot call;
     - `ieee80211_output_process`, `wifi_rf_phy_enable`, `wifi_rf_phy_disable`,
       `ieee80211_crypto_decap`: a4 = g_ic at indirect calls;
     - `check_bss_queue`, `sta_input`: a5 = g_ic at memcmp;
     - `ieee80211_ampdu_start_age_timer`: a0 = g_ic+588, a5 = g_ic.
   - There is also one **retained** address: `ieee80211_output_pending_eb` stores g_ic+420 into
     g_ic+424, the queue tail.
   - rev101 is similar (plus `wifi_get_macaddr` memcpy with source g_ic+520/526, and
     `ieee80211_crypto_encap` a4).
   - Most look classifiable (T, NL by arity, read-only memcmp; the tail stores land at +420..423).
     But they need rows and classes before premise E can be called complete.

The window argument itself is sound. Once 1–3 are done and premise E is closed (below), the nine
arms are infeasible as claimed (0xd0 unreachable).

## Premise E of PROOF-wcp-gic116 (given proofs 1–2)

- With the changes above, every one of the 81 ESCAPES-gic (flash) rows has a class: F for
  `free_bss_info`, and W for `ieee80211_crypto_encap`, re-anchored to the live ROM body.
- Premise E is **not yet closed**:
  - (a) the ROM-originated escape rows (§3 item 3) and the libespnow row (§3 item 2) are not
    enumerated;
  - (b) the `crypto_encap` row should name the ROM rev3 body;
  - (c) PROOF-wcp-gic116 §3 relies on the same romgic method (conclusion re-checked: no
    +113..119 store).
- PROOF-wcp-gic116 0xfc stays conditional until (a) is done.

## Mutation controls (one or more per proof)

| Proof | Control | Result |
|---|---|---|
| 1 | heapcheck.py with the dram_data reservation dropped | g_ic reported INSIDE HEAP (caught) |
| 2 | mutant encap: retain `sw a0,8(a1)` and `sw zero,-532(a0)` | both reported (caught) |
| 2 | `.word .text+4` hidden `bar_encap` descriptor word in an archive copy | found by datawords.py; the author's grep misses it |
| 3 | synthetic ROM listing: lui+lw store to g_ic+16 / addi form / folded offset / other-global negative | romgic: 1/3 positives, 1 false positive; romflow2: 3/3, 0 FP |
| 3 | known ROM positive g_ic+582 (`wifi_rf_phy_enable`, rev0/rev3) | romgic misses; romflow2 finds |

No held sites are described here. These proofs touch none beyond the README's count-only mention.

## Files (the reviewer's scratch directory, not tracked)

- datawords.py: addend-aware data-word census
- romwords.py: ROM data-word scan
- a0flow.py: per-function a0 store/retain tracker
- romflow2.py / romflow3.py: flow-sensitive ROM g_ic tracker; romflow3 adds offsets
- heapcheck.py: heap-region check against the ELF
- rom/*.flow2, rom/*.flow3.txt: outputs
- ctl/: mutation inputs
- romflow.py and rom/*.flow: an abandoned flow-insensitive attempt; it was too imprecise to use

---

# Second pass: re-review of 446c1313 (2026-12-22)

Scope:
- the three revised proofs;
- the new ESCAPES-rom.md, romflow.py, datawords.py and controls/;
- the PROOF-wcp-gic116 §3 note.

Checked against W-FREE-INVALID and the review-68 note in COORDINATOR-NOTES.md (c3-reach, 2026-12-22),
and against W-ISR-API (accepted 2026-12-21).

| Item | Verdict |
|---|---|
| PROOF-esc-free.md | **APPROVE** |
| PROOF-esc-crypto_encap.md | **APPROVE** |
| PROOF-mbn-gic16.md | **APPROVE** (given the existing review of ESCAPES-gic's 79 rows and Corollary P1, as stated) |
| ESCAPES-rom.md | **APPROVE** |
| Premise E of PROOF-wcp-gic116 | **closed**: no unclassed row remains. It still rests on the review of ESCAPES-gic's 79 flash rows, which this review did not redo |

## PROOF-esc-free.md

Lemma F is now split into two cases:
- (a) p inside g_ic: the call aborts;
- (b) p is the start of a live allocation: the call writes only heap memory.

Invalid frees are W-FREE-INVALID, which the coordinator has ruled on. The `MULTI_HEAP_REMOVE_BLOCK_OWNER_OFFSET`
identity, the esp_bt add_region note and the heapcheck result with its mutation are all present and
accurate. No remaining issues.

## PROOF-esc-crypto_encap.md

- The proof is re-anchored on the ROM rev3 body, with the binding (rom.ld:907) and the discarded flash
  section stated. Both ROM bodies are described correctly; I re-read them in round 1.
- The rev101 a4 is classed NL. The census now uses datawords.py; datawords-cipher.txt matches my run.
- `controls/run-datawords.sh` passes: datawords.py finds the hidden word, and the readelf|grep census
  finds 0. It needs pyelftools (listed in requirements.txt).
- Housekeeping: the ESCAPES-gic.md row itself still names the flash 0x72. The proof says the owning
  lane re-anchors it. That edit should land with the merge.

## PROOF-mbn-gic16.md and romflow.py

- romflow.py is review 68's romflow3 with a header added. On rev0, rev3 and rev101 its output is
  identical to mine.
- **Completeness of the function set.** Every ROM instruction that objdump annotates as `3fcdf860`
  (g_ic_ptr) is either `lw …,-1952(r)` or `addi …,-1952`. No gp-relative access to g_ic_ptr exists
  (0 `(gp)` uses in any ROM). The functions containing these references are exactly romflow's 18, 18
  and 17 (`comm` shows no difference).
- **Controls.** `controls/run-romflow.sh` passes:
  - synthetic listing: 3/3 positives found, the negative rejected;
  - real ROM: the +582 and +583 writers found in rev0 and rev3.
- **Fresh mutation.** I disabled the `addi -1952; lw 0` rule in a copy of romflow.py.
  - The rev3 function count drops to 13.
  - The `wifi_rf_phy_enable` +582 and `ieee80211_ampdu_start_age_timer` +583 positives disappear.
  - The synthetic `mut_addi_form` positive disappears.
  - So the committed controls catch exactly the defect that romgic had.
- The scope paragraph (3 non-libnet80211 functions, read-only, one NL escape) is accurate.
- The +16..19 conclusion is unchanged: no ROM store in any revision. The PROOF-wcp-gic116 §3 note is
  accurate.

## ESCAPES-rom.md

Spot-checked against the rev3 ROM listing and the retail ELF.

**Rows enumerated.** The rows match my romflow3 output for rev3 and rev101 exactly. rev0 matches too
(rev0 has no `sta_input` row).

**Slot identities.**
- osi +84 is `_mutex_lock(1)`, +200 is `_wifi_pm_sleep_lock_acquire(0)`, and +240 is
  `_timer_arm_us(3)`. I counted these from the wifi_osi_funcs_t declaration with the ESP32-only
  `#if` removed, and they agree with osi_arity.txt.
- `pp_wdev_funcs`+172 is `ppTxPkt`: `wdev_funcs_init` stores it at `sw a3,44(a4)` after
  `addi a4,a5,128`.
- `pp_wdev_funcs`+600 is `ic_mac_deinit`: stored at `sw a6,88(a4)` after `addi a4,a5,512`.

**NL classes.**
- `chm_get_current_channel` writes a5 (`lui a5`) before any read.
- In all five decap functions, a4 is written before it is read in straight-line order. I relied on
  livein.py for the interprocedural part.
- I trusted livein.py's `ppTxPkt` and `ic_mac_deinit` live-in sets; the tool was reviewed earlier.

**TQ (the +424 queue tail).**
- In the ROM, `ieee80211_output_process` loads the tail at 0x40044196, stores to it at offset 0, then
  sets tail = eb+40.
- In the retail flash image, all 7 users (6 named here; 1 held (private); see coordinator) that load `424(s*)` store only at offset 0 of the loaded tail:
  ieee80211_mgmt_output, ieee80211_output_process, ieee80211_psq_send_one_pkt,
  ieee80211_send_deauth_no_bss, ieee80211_send_nulldata, pwrsave_flushq.
- The other rev3 ROM loads of `424(…)` are slot loads from unrelated tables: ieee80211_set_tx_pti,
  pm_on_data_rx, ppRxProtoProc and BT functions.
- So writes through the retained tail land only at g_ic+420..423. TQ stands.

## Premise E

The rows are now:
- the 79 rows already classed in ESCAPES-gic.md;
- F (`free_bss_info`);
- W (`ieee80211_crypto_encap`, re-anchored to the ROM rev3 body);
- every ROM-originated and non-libnet80211 row in ESCAPES-rom.md.

None of them has an open class. Premise E therefore has no open row. PROOF-wcp-gic116 0xfc (and the
nine mbn sites) may move once the 79-row ESCAPES-gic review and Corollary P1 are accepted.
W-ISR-API is named as required.

No held sites are described here. The README's count-only mention is the only held material these
files touch.
