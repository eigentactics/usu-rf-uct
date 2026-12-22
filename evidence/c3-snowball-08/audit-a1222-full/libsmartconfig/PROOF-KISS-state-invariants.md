<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# AirKiss decoder state invariants: KISS_Deal_with_ht20 0x6c, 0x13c; KISS_Get_sequ_data 0x21c, 0x3f8

Author: a1222-scmesh (fork SC-B), 2026-12-22, for audit A-1222-full (fork sc1 findings). For
independent review. None of these sites is in `tools/infeasible_sites.json` yet.

Archive: `libsmartconfig.a` sha256 `ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`
(ESP-IDF v6.1.1, esp32c3), member `sc_airkiss.o`. Offsets are section offsets of each function.
Field names `S[n]` mean the AirKiss state object at byte offset n (u16 unless stated).

## Claims

| Site | Arm claimed never taken | Why |
|---|---|---|
| KISS_Deal_with_ht20 0x6c (a branch when a4 == a5 after a5 set to 2) | fall-through to 0x70 (state word not 1, not 2, at most 2) | needs state word 0 with a non-NULL state (L1) |
| KISS_Deal_with_ht20 0x13c (a branch when s3 < (unsigned) a1, s3 = S[26], a1 = (S[78] + 1) & 0xffff) | taken (to 0x14a) | state 5 has S[78] + 2 <= S[26] (L2) |
| KISS_Get_sequ_data 0x21c (a branch when s1 != a5, s1 = S[28], a5 = 1, after 0x210 == 2 and 0x216 == 3 failed) | taken (to 0xd0) | the tail path needs S[88] = 1, and S[88] = 1 implies S[28] in {1, 2, 3} (L3, L4) |
| KISS_Get_sequ_data 0x3f8 (a branch when s4 >= (unsigned) a5, s4 = S[18], a5 = S[26] >> 2; mode 3, S[68] = 1) | taken (to 0x442) | S[26] >= 4 * S[18] + 4 (L2, L5) |

## The state object and its writers

- **Two objects.** `pAkTrans` (`.bss.pAkTrans`, anchor `.LANCHOR1` in sc_airkiss.o) and `pAkDiret`
  (`.bss.pAkDiret`, `.LANCHOR2`) each hold a pointer to a `_wifi_calloc(216, 1)` block (osi+368;
  KISS_Init_Glob_Trans/Diret +0x24..+0x30, only when the pointer is NULL; otherwise they only log).
  KISS_Free_Glob_Trans/Diret free it and store 0 to the pointer (+0x20).
- **Who names them.** Over the 17 pinned archives, `nm` shows `pAkTrans`/`pAkDiret`/`pAKGuideGlob`
  undefined only in libsmartconfig.a; the only references outside sc_airkiss.o are two loads in
  sc_sniffer.o `smartconfig_get_status` (+0x7c, +0x92, `lw` then `lbu`/`lw`, no store). ESP-IDF
  sources do not name them.
- **Who receives the object.** KISS_Deal_with (+0x32/+0x4a) loads one of the two pointers into a1 and
  tail-calls KISS_Deal_with_ht20 (its only caller, +0x42). KISS_Deal_with_ht20 tail-calls
  KISS_Get_sequ_data with a1 = the same object (+0x84a..+0x86a, its only caller), only when the state
  word is 3 or 4 (+0x5c a branch when 4 < (unsigned) a4 exits above 4; +0x62 a branch when 2 < (unsigned) a4 goes to 0x84a).
- **Thread.** KISS_Deal_with and KISS_Find_channel are called only from sc_PackCallback (sc_sniffer.o,
  the promiscuous RX callback; one relocation each). KISS_Find_channel_end (its only caller is
  KISS_Find_channel_trans +0x2e2) and KISS_Find_channel_direct (only caller KISS_Find_channel +0x52)
  are the only callers of KISS_Init_Glob_Trans (+0xa2) and KISS_Init_Glob_Diret (+0x138). So every
  write below runs on the RX callback, one call at a time. The free path (esp_smartconfig_stop_local
  +0x25a..+0x340) only frees; a decoder run on a freed object is the retail UB window and outside
  the claim.
- **Store census.** Every store in sc_airkiss.o with an offset of 0..3, 18, 19, 26..29, 68, 78, 79, 88
  or 89 (any width, any base register other than sp), plus every `sw` at 16, 24, 28, 64, 68, 76 or 88
  and `sh` at 17, 25, 27, 67, 77 or 87 that could overlap them (grep of `objdump -dr` over the
  member). The hits on the state object are listed below; review 74 found four more that hit other objects: KISS_Find_channel_trans +0x250 and +0x254 (`sb` 28/26 through `*pAKGuideGlob`, the guide object) and KISS_Find_channel_end +0x27e and KISS_Find_channel_direct +0x2b6 (`g_channel_timer_init`). Bases are the state pointer unless noted:
  - state word (+0, `sw`): Find_channel_end +0xee (1), Find_channel_direct +0x1ee (s6 = 1, +0x1e8),
    KISS_Deal_with_ht20 +0x1c8 (6), +0x3f6 (2), +0x576 (1), +0x796 (3 or 4: an instruction of kind seqz + 3),
    KISS_Get_sequ_data +0x202 (5). The other `sw`/`sh` at offset 0 in the member store to the
    pointer cells (Init/Free, anchors) or to the guide object (`.LANCHOR0`, pAKGuideGlob:
    Find_channel_trans +0xd2, Find_channel_direct +0xa4, +0x124, +0x12c, +0x19a) or to stack copies.
  - S[18]: KISS_Deal_with_ht20 +0x358 and +0x42c (S[26] >> 2), +0x80c and +0x824 (P >> 2, P below).
  - S[26]: +0x310 only.
  - S[28]: +0x430 (S[26] & 3, non-zero: `bnez` at +0x352), +0x808 (0), +0x82c (P & 3, non-zero: `bnez`
    at +0x802).
  - S[68] (byte): +0x6bc (1), +0x7ec (0).
  - S[78]: +0x522 only.
  - S[88]: +0x354 (0), +0x43a (1), +0x804 (0), +0x830 (a4, which is 1: +0x702 the byte load of s0+68 into a4 and
    +0x708 a branch when a4 == a5 with a5 = 1 is the only way to +0x7f6).
  - Block copies into the object: memcpy to +5 and +11 (6 bytes each; Find_channel_end, _direct),
    to +35 (KISS_Deal_with_ht20 +0x65a, after a memset of the same length at +0x642; the SSID of a
    scan node; the length is strlen-bounded, not fixed, but stays below +67: +0x5fc requires strlen(node+51) == S[26] - S[78] - 1 <= 32, and +67 is never written, so the memset at +0x642 is bounded too (review 74)), memset of 8 bytes at +70 (+0x41a), and KISS_Get_sequ_data's memmove/memset of 10
    bytes at +188 and +200. None covers +0..+3, +18, +26..+29, +68, +78 or +88.
  - The calloc block starts zero.

## Lemmas

**L1 (state word).** A non-NULL object never has state word 0 when KISS_Deal_with_ht20 reads it.
The block is zero only between the calloc in KISS_Init_Glob_* and the first state store. Both callers
of the Init functions store 1 to the state word on the same straight path after the call, with only
`sb`/`memcpy` in between (Find_channel_end +0xa2 .. +0xee; Find_channel_direct +0x138 .. +0x1ee, where
the NULL test at +0x148 only logs). That path runs on the RX callback, so KISS_Deal_with cannot run in
between. Every other state store writes 1..6. So at 0x58 the word is in 1..6, and 0x6c is reached
only with a word in {1, 2} minus 1, i.e. 2, which takes the branch.

**L2 (lengths).** In states 3, 4, 5 and 6, S[78] + 2 <= S[26] and S[26] <= 97.
- S[26] is written only at +0x310 (state-1 path), and +0x318 resets the window if it exceeds 97
  without leaving state 1.
- S[78] is written only at +0x522 (state-2 path).
- The only store of 3/4 (+0x796) is reached through +0x55c..+0x57e: +0x568 a branch when 33 >= S[26] - S[78]
  else state 1, and +0x57e a branch when S[78] + 1 >= S[26] exits (state stays 2). So on entering 3/4,
  S[78] + 2 <= S[26].
- State 5 is stored only by KISS_Get_sequ_data (+0x202), which runs only in 3/4; state 6 only at
  +0x1c8 on the state-5 path. Neither path, nor 3/4, writes S[26] or S[78]; the only way back to
  states 1/2 is a new store of 1 or 2, after which 3 needs the checks again.

**L3 (tail index).** KISS_Get_sequ_data reaches the tail block (.L8, 0x206) only with S[88] = 1 and
index = S[18].
- idx = the post-shift word at +190 (+0xc4), > 127 (+0xcc).
- +0x110 exits unless idx <= ((S[18] + S[88]) & 0xff) + 127. S[18] <= 24 (L2: S[26] >> 2, or
  P >> 2 <= 16) and S[88] <= 1 (census), so idx <= 152 < 256 and idx & 127 = idx - 128 <= S[18] + S[88] - 1.
- .L8 needs idx & 127 >= S[18] (+0x134), hence S[88] >= 1, so S[88] = 1 (its stores are 0 or 1).

**L4 (tail mode).** S[88] = 1 implies S[28] in {1, 2, 3}. The two stores of 1 to S[88] (+0x43a, +0x830)
each follow, on the same straight path, a store of a non-zero S[28] (+0x430, +0x82c). The only store
of 0 to S[28] (+0x808) follows a store of 0 to S[88] (+0x804). KISS_Get_sequ_data stores neither.
Hence at 0x210..0x21c, S[28] is 1, 2 or 3, and 0x21c is reached only with S[28] = 1, which falls
through.

**L5 (padded mode).** In states 3/4 with S[68] = 1: S[18] = P >> 2 and S[28] = P & 3 with
P = S[78] + 1 (+0x7f6..+0x830).
- +0x708 sends the state-2 path to +0x7f6 whenever S[68] = 1 there, before +0x796. S[68] is written
  only on that path (+0x6bc, +0x7ec, before +0x702), so in 3/4 it still holds the value +0x702 read.
- At 0x3f8 the mode is 3 (a branch when s1 == 3 at +0x216) and S[68] = 1 (+0x3ee), so P = 4 * S[18] + 3, and by
  L2 S[26] >= S[78] + 2 = P + 1 = 4 * S[18] + 4. Then S[26] >> 2 >= S[18] + 1 > S[18], and 0x3f8's
  a branch when S[18] >= (unsigned) S[26] >> 2 is never taken.

## Results

- 0x6c: by L1, one-way (always taken when reached).
- 0x13c: state 5 only (+0x8e an instruction of kind bne), so by L2 S[26] >= S[78] + 2 > (S[78] + 1) & 0xffff (S[78] <= 64
  by +0x54e) and a branch when S[26] < (unsigned) S[78] + 1 is never taken.
- 0x21c: L3 and L4.
- 0x3f8: L5.

## Cases

`oracle/rv32/domain_overrides.json` labels the four witnesses (KISS_Deal_with_ht20 53, 20;
KISS_Get_sequ_data 22, 78). They still run and compare; their outcomes do not count. Consistent twins
take over the reachable arms the labelled cases also witnessed (KISS_Deal_with_ht20 0xa2, 0x19a, 0x228
from case 20's twin; 0x2da from case 51's; KISS_Get_sequ_data 0x302, 0x450, 0x4c6 from the twins of 53
and 65, 0x17c/0x188/0x1fc from those of 92..94, 0x426 from that of 90). The regrade keeps every other
arm both ways: KISS_Deal_with_ht20 61/84 -> 59/84 (new one-way 0x6c, 0x13c), KISS_Get_sequ_data
47/53 -> 45/53 (0x21c, 0x3f8).

## Scope

Retail code only; no out-of-bounds write from another object; the decoder never runs on a freed
object (the stop path's UB window). The concurrency argument rests on the RX callback being the only
caller chain of the Init functions and of the decoder.
