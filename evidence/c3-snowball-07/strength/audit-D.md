<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Domain audit D: ppAddTimCount, ppCalTxAMPDULength, ppResortTxAMPDU, ppProcessLifeTime, rcReachRetryLimit

> **Lemma M withdrawn (2026-12-19, libpp gap audit, `evidence/c3-snowball-08/README.md`).**
> `g_mesh_is_started` is written: `ieee80211_mesh_quick.o` (libnet80211) stores it through its
> section anchor `.LANCHOR4` (`.dram1.2`). `ieee80211_mesh_quick_init` +0x164 stores 1, and
> `ieee80211_mesh_quick_deinit` +0x80 stores 0; both are reached in domain from `esp_mesh_start`.
> The scans behind the lemma resolved symbols only. Every statement below that `g_mesh_is_started`
> is 0, never written, or excluded by lemma M is void. The infeasible sites resting on it are
> withdrawn from `tools/infeasible_sites.json`.
> Also withdrawn here: "g_offchan_packet_lifetime … no store anywhere". `wl_offchan.o`
> `offchan_action_tx_req` stores the request's `wait_time_ms` into it through its section anchor
> (+0x22e), and `offchan_txop_end` zeroes it. ppProcessLifeTime 0x84 is now cased.

Two-way sites only. I worked out case indices from the generators: wave41.py for the first four functions and wave31.py for rcReachRetryLimit. The counts match the edges files (29/20/31/24/23).
Link evidence: retail map a retail link map of the C3 diagnostic (default config). Its "Discarded input sections" run from line 1374 to line 22810.
ROM-table slots are offsets into pp_wdev_funcs, taken from the stores in flash wdev_funcs_init: ppCalTxAMPDULength +196, ppResortTxAMPDU +200, ppProcessLifeTime +780. I scanned ROM rev0/3/101 for loads of each slot followed by a jalr.
Coordinator fact applied: g_mesh_is_started (arena+0x3be4) is a constant 0, so any case that sets it nonzero is out of domain.

## ppAddTimCount
callers: none (no relocation names it in any of the 17 C3 archives; nm shows only the T definition in libpp pp.o); ROM table: no; ROM copy: none (absent from esp32c3.rom.ld and from the rev0/3/101 ROM ELFs).
In the retail link, `.text.ppAddTimCount` (0x1a8 bytes, pp.o) is listed under Discarded input sections at map line 10236. The body is not in the image, so no case has in-domain inputs.
- All 22 two-way sites (0x12 0x28 0x48 0x54 0x5a 0x72 0x84 0x88 0x8c 0x9a 0xc8 0xce 0xd6 0xe4 0xec 0x116 0x11c 0x12c 0x14e 0x170 0x18a 0x196): both arms are OUT because the body is unreachable in domain (dead code, gc'ed at link). VERDICT: OUT(both), proof candidate.
Summary: 22 sites, all OUT. Proof candidate: the function has no caller and is discarded by --gc-sections. Do not count it, or drop it from the census.

## ppCalTxAMPDULength
callers: ppProcessTxQ (flash; ppProcessTxQ is commented out in rom.ld). ROM table: yes (wdev_funcs_init, pp_wdev_funcs+196); the only ROM wifi caller of slot +196 is ROM ppProcessTxQ (rev0/3/101). ROM copy: 0x400016b4 is commented out in rom.ld, so the flash body runs.
Caller precondition, the same in flash and ROM ppProcessTxQ: the head frame has TX word0 bit 18 (0x40000, PP_TXDESC_AMPDU_ELIGIBLE) set, eb+36 (trc) is non-NULL, trc_isTxAmpduOperational is true and trc_tid_isTxAmpduOperational is true. Otherwise the caller calls ppAMPDU2Normal instead.
**No case has bit 18 set on the head frame.** Head f0 values are 0, 0x404000, 0x4000, 0x400001 and 0x4001, so every case's argument is outside what the real callers pass, and every arm is OUT for now. The body never tests the head's bit 18, so adding 0x40000 to every head f0 (tx_ctrl word 0) should leave the arm outcomes unchanged; it needs a re-run. The per-site notes below cover what remains after that fix.
- 0x26: head word0 bit 14 (RAW). taken->0x32: case 1 (raw head; raw frames from esp_wifi_80211_tx). not-taken->0x28: cases 0, 13 (case 0 has trc NULL, so OUT for good; case 13 is f0 0x400001, which is fine once bit 18 is added). VERDICT: OUT(both) until the bit-18 fix. After the fix: IN via case 13.
- 0x46: trc (eb+36) NULL. taken->0x54: cases 0, 18, both with trc NULL. Both callers branch to ppAMPDU2Normal when trc is NULL, so this arm is unreachable in domain (proof candidate). not-taken->0x4a: case 1. VERDICT: OUT(taken), proof candidate; not-taken is OUT until the fix.
- 0x9e: chain entry s8+40 NULL. ->0x14c: case 1. ->0xa2: case 1. VERDICT: OUT until the fix, then IN.
- 0xce: TxRxCxt[q]+76 (over-limit flag) set. ->0xd0: cases 2/4/7/17. ->0x114: case 0/1. VERDICT: OUT until the fix. After the fix: IN via case 17 (t130=5 is HT40+; stub mode 4 sets the flag and returns 100, which the real ppCheckTxAMPDUlength can do only when s3=1, true here) and case 1.
- 0xd2: s9==1 (delimiter not yet fixed). ->0xd6: case 2. ->0x114: cases 4, 17. VERDICT: OUT until the fix, then IN. Case 2 is t130=5, mode 2: flag set and return 0, which is a real outcome.
- 0xd6: s3==1 (peer HT40, trc.phy_mode 4/5). ->0xda: case 2. ->0x114: case 3 (t130=0, mode 2: flag set, return 0, which is real for any phy mode). VERDICT: OUT until the fix. After the fix, case 3 also needs a phy_mode-0 (11b) peer with AMPDU operational. I did not check that trc_isTxAmpduOperational can hold for an 11b peer, so this arm is UNSURE.
- 0xdc: current frame is not the head. ->0xe0: case 2. ->0x114: cases 4/7/17 (mode 4 on the first call, with s3=1, so the flag set plus a nonzero return is real). VERDICT: OUT until the fix, then IN.
- 0x114: ppCheckTxAMPDUlength result nonzero. ->0x1f6: case 1 (returns 100). ->0x116: case 2 (returns 0). VERDICT: OUT until the fix, then IN. The real return is 0 or a multiple of 4; stub value 100 is valid.
- 0x122: frames remain after the rejected one. ->0x124: case 2. ->0x1ec: case 2. VERDICT: OUT until the fix, then IN.
- 0x136: TxRxCxt queue head empty. ->0x138: case 2. ->0x13e: case 4. VERDICT: OUT until the fix, then IN.
- 0x156: head word0 bit 22 (AMPDU, set on resorted or recycled MPDUs). ->0x158: case 1. ->0x1fc: case 10 (0x4000 raw, first transmission). VERDICT: OUT until the fix, then IN.
- 0x178: requeue head non-NULL. ->0x23c: case 2. ->0x17c: case 1. VERDICT: OUT until the fix, then IN.
- 0x18a: s9 (no delimiter fix). ->0x18e: case 1. ->0x19e: case 2. VERDICT: OUT until the fix, then IN.
- 0x248: queued follower word0 bit 18. ->0x24a: cases 5..8 (follower 0x40000). ->0x17c: case 2/9 (follower without bit 18, for example a non-eligible frame sharing the AC queue). VERDICT: OUT until the fix. After the fix, IN is plausible; I did not confirm that a non-eligible frame can sit in the same queue.
- 0x280: flag at +76 after the follower check. ->0x282: case 5 (t130=4, mode 3, flag set and 100 returned with s3=1, which is real). ->0x2c0: case 8. VERDICT: OUT until the fix, then IN.
- 0x284: s9!=1. ->0x288: case 5. ->0x2c0: case 7 only (t130=4, mode 4). VERDICT: OUT until the fix, then IN.
- 0x288: s3!=1. ->0x28c: case 5. ->0x2c0: case 6 only (t130=0, mode 3: flag set and 100 returned with s3=0). The real ppCheckTxAMPDUlength returns 0 once it sets the flag with a4=0, so case 6 is not real. The arm is reachable in domain with flag set and return 0 (mode 2 behaviour on a follower call) and s3=0. VERDICT: OUT(not-taken); needs a new case (mode-2 follower call, t130 not 4/5, plus the bit-18 fix).
- 0x2c0: follower ppCheckTxAMPDUlength result. ->0x2c4: case 5. ->0x17c: case 8 (mode 1, second call returns 0). VERDICT: OUT until the fix, then IN.
- 0x2ce: requeue list empty after taking a follower. ->0x2d0: case 5. ->0x2d6: case 6 (q32_nxt=eb3; it does not depend on the out-of-domain part of case 6's stub). VERDICT: OUT until the fix, then IN (case 6's mode-3 call is its second call, which comes after this site on that path; recheck).
Summary: 19 sites. All arms are OUT now because no case's head frame has word0 bit 18 (0x40000), which both real callers require. Action: add 0x40000 to the head f0 of every case and re-run.
After that fix, these still need work:
- 0x46 taken (trc NULL): proof candidate, unreachable.
- 0x288 not-taken: needs a new case (flag set plus return 0 on a follower, phy_mode not 4/5).
- 0xd6 not-taken: UNSURE (needs a non-HT40 peer with AMPDU operational; t130=0 means 11b).
- 0x248 not-taken: plausible, unconfirmed.
Also noted: stub modes that set the flag and return nonzero with s3=0 do not occur in the real function.

## ppResortTxAMPDU
callers: lmacDiscardFrameExchangeSequence, lmacEndFrameExchangeSequence, ppTask (flash). ROM table: yes (wdev_funcs_init, pp_wdev_funcs+200). ROM copy: **ppResortTxAMPDU = 0x400016fc is active in esp32c3.rom.ld.** esp_rom's CMakeLists links that file unconditionally.
In the retail link, ppResortTxAMPDU resolves to 0x400016fc (map line 23881), which is the ROM stub that jumps to ROM ppResortTxAMPDU (rev0 0x4003f7b8, rev3 0x4004027a, rev101 0x40042892). The libpp body (pp.o section `.wifi0iram.44`, 0x3fe bytes) is listed under Discarded input sections at map line 10300. Every flash call and the wdev_funcs_init table slot bind to the ROM function, so the libpp body that the oracle runs never executes in domain.
- All 39 two-way sites (0x38 0x3e 0x42 0x4a 0x6e 0xce 0xd8 0x12a 0x12e 0x16a 0x17a 0x190 0x1a2 0x208 0x210 0x214 0x22c 0x246 0x250 0x25a 0x294 0x29e 0x2ac 0x2b6 0x2f2 0x2f4 0x2fa 0x306 0x316 0x338 0x342 0x35c 0x370 0x382 0x398 0x3da 0x3e0 0x3e4 0x3ec): both arms are OUT because the libpp body is not linked; the symbol is ROM-bound. VERDICT: OUT(both), proof candidate (link-level).
Summary: 39 sites, all OUT. The executed code is the ROM ppResortTxAMPDU, which differs per revision. The coordinator should decide whether this target should be the ROM bodies rather than libpp. I did no per-site input review, since none of it can count.

## ppProcessLifeTime
callers: lmacMSDUAged and lmacSetTxFrame (flash; both pass a0=esf_buf, a1=timer word, a2=&lifetime on the stack; the cases pass (eb, 0, out_buf)). ROM table: yes (wdev_funcs_init, pp_wdev_funcs+780), but no ROM wifi function in rev0/3/101 loads slot +780. ROM copy: none.
Writers I found for TX word0 bits (flash archives and the rev3 ROM):
- bit 5 (0x20): only ieee80211_pm_tx_null_process, on null or keep-alive data frames.
- 0x10000 (TX_DISCARD): only offchan_txop_start, on the vendor-specific action frame that ieee80211_construct_action_vendor_spec builds.
- 0x40000 (PREFIXED): ieee80211_encap_esfbuf, on data frames, including keep-alive data via ieee80211_encap_keep_alive_data.
- 0x400000 (AMPDU): ppRecycleAmpdu and ppResortTxAMPDU, on aggregate MPDUs.
- g_offchan_packet_lifetime (libnet80211 wl_offchan.o .bss). **Corrected 2026-12-19:** this note said "no store anywhere", from a scan for relocations naming the symbol. `wl_offchan.o` writes it through its section anchor `.LANCHOR18`: `offchan_action_tx_req` 0x22e stores the off-channel lifetime (`sw s8`), and 0x2ec and `offchan_txop_end` 0x10a store 0. So it is non-zero during an off-channel action TX (`../anchor-audit/README.md`).
- 0x1a: word0 bit 22 (AMPDU) clear. taken->0x52: case 0 (f0=0, ordinary frame). not-taken->0x1c: case 1 (f0=0x400000, a resorted/recycled MPDU going back through lmacSetTxFrame). VERDICT: IN.
- 0x28: word0 & 0x10020 == 0. taken->0x6a: case 0. not-taken->0x2a: case 8 (f0=0x20, fc 0x08 data: the null/keep-alive data from ieee80211_pm_tx_null_process). VERDICT: IN.
- 0x34: word0 bit 18 (prefixed). not-taken->0x38: case 8. taken->0x36: cases 3, 11, 12. Case 3 is 0x450020 and case 11 is 0x440020, both with AMPDU set on a bit-5 keep-alive frame, which I did not establish. Case 12 is 0x50000, TX_DISCARD on a data frame, which has no writer. VERDICT: OUT(taken). Needs a new case: f0=0x00040020 with fc 0x08 at +8, the prefixed keep-alive data (encap_keep_alive_data -> encap_esfbuf sets bit 18, then pm_tx_null_process sets bit 5). Whether encap_esfbuf's bit-18 condition holds for keep-alive frames is unverified.
- 0x40: (fc & 0x0c) != 0. not-taken->0x8c: case 8 (data). taken->0x42 (management): cases 4, 5, 6, 13, 14, 17. All have word0 0x10020 or 0x410020 on a management frame, but bit 5 is only ever written on data frames. VERDICT: OUT(taken). Needs a new case: f0=0x00010000 with fc 0xd0, the offchan_txop_start action frame.
- 0x4a: management subtype != probe request. ->0x74: cases 5, 6, 14, 17, 18, 23, all with 0x10020 on management frames, so OUT. The in-domain input is the same new case f0=0x10000 with fc 0xd0. ->0x4e (probe request): cases 4 and 13, also 0x10020. Neither TX_DISCARD nor bit 5 is ever set on a probe request (the only writers are on the off-channel action frame and on null/keep-alive data). VERDICT: OUT(both). 0x74 needs the new case; 0x4e is unreachable in domain (proof candidate, given the writer scan).
- 0x84: g_offchan_packet_lifetime == 0. taken->0x6a: case 5 (0x10020 on an action frame, out of domain through its flags). not-taken->0x86: cases 6, 14, 17, 18, 23 (off_life nonzero). **Corrected 2026-12-19:** this verdict said "the global is never written and stays 0. VERDICT: OUT(both)". The global is written (above), so the not-taken arm is in domain during an off-channel action TX, and those cases are judged by their other inputs. VERDICT: OUT(taken) as below; the not-taken arm is not OUT on the global. The taken arm needs the new case (f0=0x10000, fc 0xd0, off_life 0). The not-taken arm is unreachable in domain (proof candidate).
Summary: 8 two-way sites; 0x1a and 0x28 are IN. OUT arms:
- 0x34 taken: new case f0=0x40020 (prefixed keep-alive data).
- 0x40 taken, 0x4a ->0x74 and 0x84 taken: one new case, f0=0x00010000, fc 0xd0, g_offchan_packet_lifetime 0.
- 0x4a ->0x4e (probe request with discard/bit 5): proof candidate.
- 0x84 not-taken (g_offchan_packet_lifetime nonzero): **withdrawn 2026-12-19**. It was a proof candidate (PROOF-offlife), but the global is written through `.LANCHOR18`. The arm is feasible; lane 1's libpp batch adds its case.
No case sets g_mesh_is_started.

## rcReachRetryLimit
callers: lmacProcessShortRetryFail and lmacProcessLongRetryFail (flash; a0 = esf_buf+44, the TX descriptor; +5 is the attempt count the callers increment as a byte; +28 is the rc schedule). ROM table: no. ROM copy: none.
- 0x9c: g_mesh_is_started == 0. taken->0xd6: case 1 (mesh 0). not-taken->0x9e: cases 4, 5, 11, 14..21, every one with mesh nonzero. g_mesh_is_started is constant 0 (coordinator fact), so this arm is unreachable in domain. VERDICT: OUT(not-taken), proof candidate.
- 0xa4: mesh clamp of the schedule limit to 11; it is reached only below 0x9e's not-taken arm. ->0xaa: cases 4/11/18/19. ->0xa8: cases 5/14..17/20. All have mesh nonzero. VERDICT: OUT(both), proof candidate (the site is unreachable).
- 0xc2: attempts (+5) <= 4. taken->0xd2: case 2 (2 attempts). not-taken->0xc6: case 1 (5 attempts, an ordinary 5th retry failure). VERDICT: IN.
- 0xd0: word0 bit 27 (PROBE_RESP, set by ppTxProtoProc on an individually addressed probe response, for example from the SoftAP). taken->0xb2: case 0 (0x08000000, 5 attempts). not-taken->0xd2: case 1. VERDICT: IN.
Summary: 4 sites; 0xc2 and 0xd0 are IN. 0x9c not-taken and both arms of 0xa4 are OUT as proof candidates (g_mesh_is_started is constant 0).
