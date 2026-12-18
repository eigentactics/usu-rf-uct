<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Counted-arm domain audit A: lmacSetTxFrame, ppTxPkt, ppProcTxSecFrame, ppEnqueueTxDone, ppRecycleRxPkt, ppAssembleAMPDU

Method notes:
- Two-way sites and arms come from the edges files. Case numbers are edges-file indices (I re-derived the generator order and checked the totals: lmacSetTxFrame 72, ppTxPkt 19, ppProcTxSecFrame 21).
- Arena is 0x400000 in every case.
- A case counts as in domain only if every input it actually reads on its path is in domain. Inputs it never reads do not count against it.
- Callers come from reloc_graph.py. ROM callers come from loads of `pp_wdev_funcs` slots in the rev0, rev3 and rev101 ROM ELFs. Slot byte offsets, from wdev_funcs_init: ppTxPkt 172, ppProcTxSecFrame 216, ppEnqueueTxDone 224, lmacSetTxFrame 232, ppAssembleAMPDU 344.
- The coordinator's fact is applied: `g_mesh_is_started` is constant 0, so any case with fixture arena+0x3be4 != 0 is OUT.

Shared facts used below:
- **Buffer types (esf_buf +26).** Types that real allocators store:
  - net80211 `ic_ebuf_alloc`: 1, 2, 3, 4, 7, 9
  - `ieee80211_alloc_tx_buf`: 9
  - pp: `ppTxFragmentProc` 10, `ppPrepareBarFrame` 5
  - `esf_buf_setup` static pools: 8, 1, 9, 10, 5
  - `wDev_IndicateFrame` / `wDev_IndicateAmpdu`: 7 or 8

  No allocator stores type 0 or type 6. `g_eb_list_desc[0]` is all zero. The ROM `li 6` scan found only `wifi_log` levels.
- **TX descriptor word1 (txdesc+4): TID and AC.**
  - `ieee80211_set_tx_desc` is ROM-linked at 0x4000186c; flash and ROM behave the same. It maps TID 0/3 to AC 2, TID 1/2 to AC 3, TID 4/5 to AC 1, and every TID >= 6 (8..15 included) to AC 0.
  - `esf_buf_alloc` initialises word1 |= 15, giving TID 15 with AC 0.
  - Several functions store the whole byte as 7 (TID 7, AC 0): `ieee80211_output_raw_process`, the FTM and vendor-action builders, and `ppMapTxQueue` (which runs after ppTxPkt's check).
  - `ieee80211_amsdu_send_check` sets the TID only.

  No writer in the 6 Wi-Fi archives or the 3 ROMs produces AC 4, and none produces a TID >= 8 with a matching AC.
- **ppMapTxQueue returns only 0 or 1 in domain.** Its return paths give 0, 1, or the result of `pm_on_data_tx` -> `pm_tx_data_process`. That function returns a byte holding 0 or 1, except on its mesh branch (`esp_mesh_quick_funcs`+0x80), which is gated on `g_mesh_is_started`.
- **lmacConfMib** (lmac.o .data, also `lmacConfMib_ptr`; storescan and ROM found no store through the pointer):
  - +0 (msdu_lifetime[0]): only `lmacInit` writes it, always 1536.
  - +8 (msdu_lifetime[1]): `lmacInit` writes 1024; `ieee80211_mesh_quick_init` (from ieee80211_ioctl) writes 768 or 1280; `esp_wifi_internal_set_msdu_lifetime(a0, a1)` stores a1 there.
  - +45/+46 (11b PLCP mode and enable): only `esp_wifi_set_11b_tx_plcp(a0 -> +46, a1 -> +45)` writes them.

  Neither `esp_wifi_set_11b_tx_plcp` nor `esp_wifi_internal_set_msdu_lifetime` is declared in any ESP-IDF header. `esp_wifi_set_11b_tx_plcp` has no caller in any C3 archive or ROM. `esp_wifi_internal_set_msdu_lifetime` has one caller, `ieee80211_mesh_quick_init`.
- **trc+126 (ampdu_spacing):** written only by `rcUpdateAMPDUParam` (trc.o), with values in {20, 40, 76, 148}, or left at 0 by the zeroed trc. The ROM stores to +126 that I found are all in BT code. `rc_get_trc` (ROM 0x40042aa4) returns NULL when no per-connection trc matches.
- **ROM-linked bodies.** esp32c3.rom.ld defines `ppEnqueueTxDone = 0x400016cc` and `ppRecycleRxPkt = 0x400016f8`. In a retail link (a retail link map and ELF of the C3 diagnostic), both symbols resolve to ROM and the libpp sections (.wifiextrairam.47 and .wifiextrairam.15 of pp.o) are listed under "Discarded input sections". So the libpp bodies of these two functions never execute in a real image; the ROM bodies run instead.
  - ppEnqueueTxDone: the ROM bodies (rev0, rev3, rev101) have the same bit-26 test but no NULL assert.
  - ppRecycleRxPkt: I did not compare its ROM body.

## lmacSetTxFrame
callers: lmacTxFrame (only flash caller; passes `li a1,0`); ROM table: yes (wdev_funcs_init slot 232; the only ROM loader of that slot is ROM lmacTxFrame rev0/rev3, which rom.ld leaves unlinked, so it is not reachable); ROM copy: none (`/*lmacSetTxFrame = 0x40001628*/` is commented out)

Read these four conditions first; the verdicts below depend on them:
- **(L1) msdu_lifetime[1].** All 72 cases put a value in {0, 10, 1000, 3000} at lmacConfMib+8. The non-mesh, non-AMPDU path reads it at 0x1f6. No declared writer stores those values; only the undeclared `esp_wifi_internal_set_msdu_lifetime` can.
  - If the coordinator rules that setter out of domain, every non-AMPDU case is out at its tail.
  - Fix in either case: set +8 = 1024 in all cases.
  - The IN verdicts below assume the L1 ruling goes in favour. Only site 0x1ec's arm choice actually depends on this value.
- **(L2) AMPDU path.** Every non-mesh AMPDU case (word0 bit 22) has +0 = 1000, but +0 is only ever 1536.
- **(L3) word1.** Every case that reaches 0x154 has an invalid word1 (TID/AC):
  - orig cases: 0x401480 (AC 8)
  - stf default: desc4 0x80 (AC 8)
  - desc4 0x35: TID 5 with AC 3, which ppTxPkt would hang on
  - desc4 0xf5: AC 15
- **(PLCP)** Arms reached only by cases with lmacConfMib+46 != 0 are UNSURE. The only writer is the undeclared, uncalled `esp_wifi_set_11b_tx_plcp`. The coordinator needs to rule whether such an exported symbol counts as public API.

Sites:
- 0xc: a1 (use our_wait_eb) == 0. taken->0x46: case 19 (a1=0, as lmacTxFrame passes). not-taken->0xe: cases 4, 17, 18 only, all with a1=1. Every caller passes a1=0, and `our_wait_eb` has no writer at all. VERDICT: OUT(0xe), proof candidate.
- 0x28: word0 bit 18 (prefixed). taken->0x2c: case 19. not-taken->0x2a: case 4 (a1=1, mesh) and case 23 (0x440000, AMPDU path with +0=1000, L2). VERDICT: OUT(0x2a), new case needed: 0x440008 with +0=1536.
- 0x3e: word0 bit 22 (AMPDU). taken->0x4c: case 19. not-taken->0x40: cases 4, 12, 22, 23, 61, all a1/mesh or L2. VERDICT: OUT(0x40), new case: AMPDU frame with +0=1536.
- 0x50: word0 bit 7 (FRAGMENT, set by ppTxFragmentProc). taken->0xf0: case 19. not-taken->0x52: case 24 (0x81, one chained fragment). VERDICT: IN.
- 0x5a: word0 bit 6 (LAST_FRAGMENT). taken->0x62: case 26 (0xc0). not-taken->0x5c: case 24. VERDICT: IN.
- 0x60: chained free_next != 0 (count loop). taken->0xe2: case 24 (next present). not-taken->0x62: case 24 (end of chain). VERDICT: IN.
- 0x76: mib+46 (11b PLCP enable). taken->0x94: case 19 (+46=0, the lmacInit default). not-taken->0x78: only cases with +46=1. VERDICT: UNSURE(0x78), see PLCP.
- 0x80: mib+45 mode != 0. 0x84 (case 8) and 0x1ac (case 53) are reached only by +46=1 cases. VERDICT: UNSURE(both), PLCP.
- 0x8c: (rate-4) > 3 under mode 1. 0x94 (case 45) and 0x90 (cases 47, 49) are reached only by +46=1 cases. VERDICT: UNSURE(both), PLCP.
- 0x1b6: (rate-1) > 2 under mode 0. 0x1ba (cases 5, 55, 57) and 0x94 (cases 6, 53, 59) are reached only by +46=1 cases. VERDICT: UNSURE(both), PLCP.
- 0xa2: g_mesh_is_started. taken->0x1be: case 19. not-taken->0xa6: 16 cases, all mesh=1. VERDICT: OUT(0xa6), proof candidate (constant 0).
- 0xb2: mesh remaining <= limit. Reachable only after 0xa6, so both arms (0xb6 and 0xbc) are reached only by mesh=1 cases. VERDICT: OUT(both), proof candidate.
- 0xb8: timeout == 0 -> 1. Also reached from the non-mesh 0x1f0 path. taken->0xba: case 66 (frame stamped (lifetime-500us) ago; remaining >> 10 == 0). not-taken->0xbc: case 67. Both are aged-frame timings, which are in domain. VERDICT: IN (L1).
- 0xfc: ac+12 & 0xff00ff00 (ac bytes 13/15). taken->0xfe: case 19. not-taken->0x62: case 15 only, which is mesh=1. Byte 13 is written nonzero in domain by lmacProcessTxopSuccess, lmacProcessTxopQComplete and lmacProcessTxSuccess (`sb ...,13(ac)`). VERDICT: OUT(0x62), new case needed: a12=0x0100 with mesh=0.
- 0x102: ac+24 TXOP limit == 0. The limit comes from the AP's EDCA parameters, so it is peer-controlled. taken->0x19a: case 27 (limit 0). not-taken->0x104: case 19 (100). VERDICT: IN.
- 0x108: ac+28 TXOP frame count != 0. lmacSetTxFrame itself stores the ppCalTxopDur count there. taken->0x10a: case 19 (0). not-taken->0x19a: cases 20, 21 (5). VERDICT: IN.
- 0x122: txq[q] blocked byte (pTxRx+48(q+1)). ppInitTxq sets it to 1 for queues 0..2; ppEnable/DisableQueue toggle it. taken->0x124: case 19. not-taken->0x19a: case 39 (queue 5 blocked). VERDICT: IN.
- 0x128: word0 & 0x402 (no-ACK). taken->0x12a: case 19. not-taken->0x19a: case 34 (0x0a, group-addressed data; ppTxProtoProc sets bit 1). VERDICT: IN.
- 0x140: word0 & 0x40088 == 8 (plain data). taken->0x144: case 19. not-taken->0x19a: case 63 (word0 bit 0 only; ieee80211.o `ori ...,1` sets bit 0). VERDICT: IN.
- 0x148: trc (eb+36) == NULL. taken->0x14a: case 19. not-taken->0x19a: case 13 only, which has +46=1. NULL trc is itself in domain (rc_get_trc). VERDICT: UNSURE(0x19a), PLCP. If PLCP is ruled out, add a case with has_trc=0 and +46=0.
- 0x150: trc phy_mode (+130) == 1. 0 is in domain: trc_update_def_rate stores 0, rcUpdateAMPDUParam stores its argument. taken->0x154: case 19. not-taken->0x19a: case 14 only (+46=1). VERDICT: UNSURE(0x19a), PLCP; same fix pattern (t130=0, +46=0).
- 0x162: lmacRequestTxopQueue (ROM 0x400016ec) result. taken->0x164: case 19, word1 0x80 (L3). not-taken->0x62: case 9, word1 0x401480 (L3) and +46=1. VERDICT: OUT(both), new cases: desc4 a valid TID/AC pair (e.g. 0x20 or 0x31) with req 1 and req 0.
- 0x17e: ppCalTxopDur count != 0. taken->0x180: case 19 (L3). not-taken->0x18a: cases 36, 37 (desc4 0x35 / 0xf5, L3) and case 8 (L3, PLCP). VERDICT: OUT(both), same desc4 fix with dur 5 and dur 0.
- 0x1a6: rate byte (desc+12) - 16 <= 15 (HT rates). taken->0x62: case 21 (rate 2). not-taken->0x1aa: case 20 (rate 20, MCS). VERDICT: IN.
- 0x1c6: AMPDU selects lifetime +0 over +8. taken->0x1f6: case 19. not-taken->0x1c8: cases 12, 22, 23, 61, all with +0=1000 (L2). VERDICT: OUT(0x1c8), new case: +0=1536.
- 0x1ec: remaining >= lifetime. taken->0xbc: case 19 (stamp == now). not-taken->0x1f0: cases 66, 67 (aged frame). VERDICT: IN, conditional on L1; otherwise re-run cases 19, 66 and 67 with +8=1024 and timings scaled to it.

Summary: 26 two-way sites.
- 11 IN: 0x50, 0x5a, 0x60, 0xb8, 0x102, 0x108, 0x122, 0x128, 0x140, 0x1a6, 0x1ec.
- OUT, proof candidates (unreachable in domain):
  - 0xc->0xe (a1 always 0; our_wait_eb never written)
  - 0xa2->0xa6 (mesh constant 0)
  - 0xb2, both arms (mesh constant 0)
- OUT, need new cases:
  - 0x28->0x2a, 0x3e->0x40, 0x1c6->0x1c8: use +0=1536
  - 0xfc->0x62: a12=0x0100 with mesh 0
  - 0x162 and 0x17e, both arms each: give desc4 a valid TID/AC pair
- UNSURE (PLCP ruling): 0x76->0x78, 0x80 both, 0x8c both, 0x1b6 both, 0x148->0x19a, 0x150->0x19a.
- Global condition L1: every case needs lmacConfMib+8 = 1024 unless the coordinator counts `esp_wifi_internal_set_msdu_lifetime` as public API.

## ppTxPkt
callers:
- flash: ieee80211_output_pending_eb, ieee80211_output_process, ieee80211_output_raw_process, ieee80211_pm_tx_null_process, ic_tx_pkt. Every one passes `li a1,1`; ic_tx_pkt is itself called from hostap, power, scan, mesh_quick and output.

ROM table: yes (slot 172; ROM rev101 ieee80211_output_pending_eb calls it with `li a1,1`). ROM copy: none linked (`//ppTxPkt = 0x40001724`).

Sites:
- 0x20: ic_interface_enabled (bit of wDevCtrl+49; 0 when the interface is stopped while frames are pending, a race). taken->0x62: case 4 (enabled, TID 4/AC 1, sec 0, map 0, a1=1, idle 0). not-taken->0x22: case 1 (disabled, type 1). VERDICT: IN.
- 0x50: buffer type == 1 after recycle. taken->0x134: cases 0, 2, 7, all type 0, which no allocator produces. not-taken->0x54: case 1 (type 1). VERDICT: OUT(0x134), new case: type 3 or 9 (e.g. e26=3).
- 0x6c: TID > 7.
  - taken->0x70: case 4.
  - not-taken->0x88: cases 6, 17, 18 only, all TID 8/15 with AC 4. No writer produces AC 4, and set_tx_desc gives AC 0 for TID >= 8. A TID >= 8 frame would therefore reach only the 0x8c assert-hang.
  - VERDICT: OUT(0x88), proof candidate. I found no path that hands ppTxPkt a frame skipping set_tx_desc (still carrying TID 15 / AC 0 from alloc); if one exists, the arm is reachable only as the run-up to the hang.
- 0x7a: TID in {0, 3}. taken->0x88: cases 2, 7, 8, 9, 12. Each is out: case 2 reads type 0 at 0x42; the others have map 2/3 (see 0x16c). not-taken->0x7c: case 4. VERDICT: OUT(0x88), new case: TID 0/AC 2 with map 0, a1=1.
- 0x80: TID <= 2. taken->0x88: cases 3 (a1=0), 10, 11 (map 3). not-taken->0x84: case 4. VERDICT: OUT(0x88), new case: TID 1/AC 3 or TID 2/AC 3 with map 0, a1=1.
- 0xce: ppProcTxSecFrame == 1. It returns 1 when a prefixed frame's trc is NULL; this is in domain via rc_get_trc NULL (race). taken->0x40: case 2 only, which reads type 0. not-taken->0xd2: case 4. VERDICT: OUT(0x40), new case: sec 1 with type 1 or 3.
- 0xf2: ppMapTxQueue == 0. taken->0xf4: case 4. not-taken->0x16c: cases 6..18. Of those, only map 1 is in domain, and only case 6 has map 1 (TID 8/AC 4, out). VERDICT: OUT(0x16c), new case: map 1 with TID 0/AC 2.
- 0x130: kick (a1) != 0. taken->0x132: case 3 only (a1=0). Every flash and ROM caller passes 1. not-taken->0x140: cases 4, 5. VERDICT: OUT(0x132), proof candidate.
- 0x14e: lmacIsIdle (returns 0/1). taken->0x132: case 4 (0). not-taken->0x150: case 5 (1). VERDICT: IN.
- 0x16c: map == 1. taken->0x1ae: cases 7..18 (map 2/3); ppMapTxQueue returns only 0/1 in domain. not-taken->0x170: case 6 only (TID 8/AC 4, out). VERDICT: OUT(0x1ae), proof candidate; OUT(0x170), new case (map 1, TID 0/AC 2).
- 0x1b0: map == 2 (the logged mesh return). Both arms (0x1b4 case 7, 0x132 cases 8..18) need map >= 2. VERDICT: OUT(both), proof candidate (the only source of a 2 is the mesh branch of pm_tx_data_process).

Summary: 11 sites.
- IN: 0x20, 0x14e.
- OUT, proof candidates: 0x6c->0x88, 0x130->0x132, 0x16c->0x1ae, 0x1b0 both arms.
- OUT, need new cases: 0x50->0x134 (type 3), 0x7a->0x88 and 0x80->0x88 (valid TID/AC with map 0, a1=1), 0xce->0x40 (sec 1 with a real type), 0xf2->0x16c and 0x16c->0x170 (map 1 with valid TID/AC).

## ppProcTxSecFrame
callers: ppTxPkt (flash); ROM table: yes (slot 216; the only ROM loader is ROM ppTxPkt, which is not linked); ROM copy: none.

Domain of the inputs:
- Cipher nibble (word4 bits 8..11): {0, 1 WEP, 2 TKIP, 3 CCMP, 4 SMS4, 9 GCMP}. Writers are ieee80211_encap_esfbuf, construct_action_vendor_spec and auth_construct, all of which take it from the key's cipher struct (first word of the `wep`/`tkip`/`ccmp`/`sms4`/`gcmp` .data).
- PREFIXED (word0 bit 18): set by ieee80211_encap_esfbuf+0x2d8 when the node's TID has an active Block Ack session.
- trc+126: {0, 20, 40, 76, 148}.
- First-loop cases (0..6) carry hdr_len = 0x1200 (4608) and len = 0x40 at eb+20/+22. These are halves of the fixture's hdr pointer, not header lengths. The prefixed path reads hdr_len at 0xda.

Sites:
- 0x1a: cipher index (nibble-1) > 8. taken->0x2c: case 0 (no cipher, unprefixed). not-taken->0x1e: case 7 (TKIP, unprefixed). VERDICT: IN.
- 0x78: (word0 & 0x44000) != PREFIXED. taken->0x124: case 0 (word0 0, open network). not-taken->0x7c: cases 1, 3, 4, 5, 6, 15..20, all out (see 0x7c, 0x9a, 0x104). VERDICT: OUT(0x7c), new case needed (see 0x104).
- 0x7c: trc == NULL.
  - taken->0x12e: case 1 only. Its prefix + WEP pairing cannot occur: no aggregation with WEP, and retail's own 0xac assert rejects it. NULL trc on a prefixed frame is in domain (rc_get_trc NULL after the per-connection trc is removed).
  - not-taken->0x80: cases 3..6 and 15..20. Every one has trc+126 outside {0, 20, 40, 76, 148} (5000, 100, 141, 135, 200) or the junk hdr_len.
  - VERDICT: OUT(both), new cases: CCMP or open with prefix, trc NULL; and the 0x104 fix.
- 0x9a: cipher == CCMP. taken->0xda: cases 3, 4, 15, 20 (t126 0 with hdr 4608, 5000, 100, 200). not-taken->0x9e: cases 5, 6, 16..19 (t126 100, 5000, 141, 135, 200). VERDICT: OUT(both), new cases.
- 0xa6: (word4 & 0xb00) == 0 (open or SMS4). taken->0xda: cases 5, 16..19 (t126 out). not-taken->0xa8: case 6 (GCMP, t126 5000, hdr 4608). VERDICT: OUT(both), new cases.
- 0x104: segment length + 3 >= spacing (no padding).
  - Both arms are in domain with real spacing values: 20 gives no padding; 148 with a short frame gives padding.
  - taken->0x110: cases 3, 5, 15, 17. not-taken->0x108: cases 4, 6, 16, 18, 19, 20. None uses a real spacing value.
  - VERDICT: OUT(both), new cases: prefixed CCMP (and open/GCMP) frames with t126 in {20, 148}, a realistic hdr_len (header plus the 8-byte prefix) and len.

Summary: 6 two-way sites.
- IN: 0x1a.
- OUT, need new cases: 0x78->0x7c, 0x7c both, 0x9a both, 0xa6 both, 0x104 both. One small family covers them all: prefixed (not raw) frames, cipher in {0, 3, 4, 9}, trc+126 in {20, 40, 76, 148}, realistic hdr_len/len, trc NULL for 0x7c->0x12e.

## ppEnqueueTxDone
callers: lmacTxDone, ppDiscardMPDU; ROM table: yes (slot 224; ROM lmacTxDone rev0/3/101 loads it); ROM copy: 0x400016cc ACTIVE. The libpp body is discarded in a real link (see shared facts); the ROM body runs.
- 0x40: word0 bit 26 (NO_TXDONE).
  - taken->0x4e: case 0 (word0 0). In domain.
  - not-taken->0x42: case 1 (word0 0xffffffff). No writer of word0 bit 26 exists. I checked:
    - every `lui 0x4000` and every bit-26 insert across the 6 Wi-Fi archives (plus core and mesh) and the 3 ROMs
    - the g_eb_list_desc txdesc_init words
  - Also, nothing increments pTxRx+31, the counter this arm decrements.
  - VERDICT: OUT(0x42), proof candidate.

Summary: 1 site. OUT 0x40->0x42 (proof candidate). Note that the audited body is ROM-shadowed in retail.

## ppRecycleRxPkt
callers: esp_wifi_internal_free_rx_buffer, ic_ebuf_recycle_rx (which rom.ld links to ROM), ppClearRxFragment, ppRxFragmentProc, ppRxPkt; ROM table: yes (wdev_funcs_init references it; I did not resolve its slot); ROM copy: 0x400016f8 ACTIVE. The libpp body is discarded in a real link; the ROM body runs.
- 0x14: buffer type == 6.
  - not-taken->0x18 (type 6): case 1 only. No allocator stores type 6. Case 1 also sets rx_block_size (pTxRx+952) to 128, while its writers store only 1600 (pp_attach) or 0x8a4 (wDev_Rxbuf_Init).
  - taken->0x6a: case 0 only, type 0, which no allocator stores. RX buffers of type 7/8 (wDev_IndicateFrame / wDev_IndicateAmpdu) reach this arm in domain through esp_wifi_internal_free_rx_buffer, ppRxPkt and the other callers.
  - VERDICT: OUT(0x18), proof candidate (type 6 never allocated in this SDK). OUT(0x6a), new case: type 7 or 8.

Summary: 1 site. OUT 0x14->0x18 (proof candidate); OUT 0x14->0x6a (new case: type 7/8). Note that the audited body is ROM-shadowed in retail.

## ppAssembleAMPDU
callers: ppCalTxAMPDULength; ROM table: yes (wdev_funcs_init slot 344); ROM copy: none (`/*ppAssembleAMPDU = 0x400016a8*/`).
- No two-way sites in the edges file. The only conditional, 0x30, is one-way (->0x5c).

Summary: 0 counted sites, nothing to audit.
