<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_ieee80211_data_extract: ten sites one-way in domain (length, frame pointer, AP cipher byte)

Author: a1222-scmesh (fork SC-A), 2026-12-22. **Pending independent review.** Archive: the pinned C3
`libsmartconfig.a`, member `sc_ieee80211.o` (`.text.sc_ieee80211_data_extract`). Audit A-1222-full WRONG
finding: ten counted sites rested only on cases with a length <= 100 or 23, a NULL frame, or an AP node whose
cipher byte was 12.

## Claim

| Site | Outcome claimed unreachable | Fact |
|---|---|---|
| 0x0 a branch when a1 > 0 | not taken (to 0x4: length <= 0) | F1 |
| 0x32 a branch when a0 is zero | taken (to 0x8: frame NULL) | F2 |
| 0xb6 a branch when s6 < s1 | taken (to 0x8: length < header length) | F1 |
| 0xea a branch when s3 != 12 | not taken (to 0xee: cipher byte 12) | F3 |
| 0xf2, 0x100, 0x106, 0x11a, 0x128, 0x12c | never executed (both outcomes) | only reached through 0xea's fall-through |

(0x138 and 0x13e, approved class A/B log guards, lie in the same subtree; their entries are unchanged.)

## Facts

**F1, length.** The only relocation naming `sc_ieee80211_data_extract` in the 17 pinned archives is the
`R_RISCV_CALL` at `sc_recv_callback`+0x36, which passes a1 = its own a1 (s1, +0xa/+0x2c). The only relocation
naming `sc_recv_callback` is `sc_sniffer_cb`+0xa, which does not write a0..a2 before the call. The only
relocation naming `sc_sniffer_cb` is the tail call at `sc_pack_handle`+0x3c with a1 = a5 - 4 (+0x38), reached
only when +0x2c..+0x34 (a4 = a5 + -127; a3 set to 1073; a branch when a3 < (unsigned) a4 to return) leave a5 - 127 <= 1073
unsigned, i.e. a5 in [127, 1200]. So the length is in [123, 1196] at entry. The header length s1 is at most 36
(24 or 30 at +0x96/+0x9c, + 2 at +0xb4, + 4 on the order path), so 0xb6's taken arm needs a length < 36: never.
0x0's not-taken arm needs a length <= 0: never.

**F2, frame.** `sc_recv_callback`+0x2e passes a0 = its a0 + 48. Its a0 is `sc_pack_handle`'s a0 (the promiscuous
rx buffer; `sc_sniffer_cb` passes it through), which `sc_pack_handle` already dereferences at +0x10 (the word load of a0+44 into a5)
before the call. A pointer the caller loads through is not NULL (a NULL load faults first: PMP entry 0 denies
[0, 0x20000000), `evidence/c3-snowball-08/audit-a1222/libespnow/PROOF-P-abort-pmp-null.md`), and buffer + 48 is
then not 0 either. So 0x32 is never taken. (The record a3 is `sp+8` of `sc_recv_callback`, +0x26.)

**F3, cipher byte.** 0xd8 calls `sc_get_apinfo`; 0xe0 returns on NULL; 0xe2/0xe4 load byte +48 or +49 of the
node it returns (s3 = 1 for ToDS, else 0). `sc_get_apinfo` returns a node of the pAPListHead list (or NULL).
Store census of byte offsets 48 and 49 over every instruction of `libsmartconfig.a` (all base registers,
`sb`/`sh`/`sw` with displacement 45..49): the only stores that cover node+48/+49 are `sc_add_bss`+0xd6
(`sh` of 0x101: bytes 1, 1), +0x11e and +0x12e (`sb` of `sc_ciper_type_transfer`'s result). The two `sw` at
displacement 44 (`sc_PackCallback`+0x5e, `TOUCH_Deal_with`+0x56) cover bytes 44..47 only; the `sb` at 46/47 cover 46/47 only; the `memcpy`s in `sc_add_bss` write node+0..+5 (+0x7e)
and node+51..+82 (+0x92, 32 bytes). `sc_ciper_type_transfer` returns `.rodata.CSWTCH.657` bytes 0, 1, 1, 2, 3, 4 for
inputs 0..5 (+0x0..+0x14) and 255 otherwise (+0x56). Nodes are allocated zeroed (`_wifi_calloc(92, 1)`). The
list nodes are private to `sc_sniffer.o`/`sc_ieee80211.o` (no pinned archive other than `libsmartconfig.a` has a relocation
against pAPListHead). The census covers fixed-displacement stores, and memcpy/memset only in `sc_add_bss`; a mem*/str* call elsewhere whose destination is derived from a node pointer was checked by hand at each node user (review 74: `sc_recv_completed` uses the node only as a memcpy source, and the KISS/TOUCH destinations are their own objects), with no store into node+48/+49. So the byte is in {0, 1, 2, 3, 4, 255} and 0xea's fall-through (== 12) never happens.
Assumption outside the claim, as in review 32: no out-of-bounds write from another object.

## Cases

`targets._W49_ARG_RULES["sc_ieee80211_data_extract"]` labels, with no twin: generic base cases 0..11 (length
0..100, case 3 also a NULL frame), searched case 28 (length 23), searched cases 29..34 (AP cipher byte 12). The
hand domain cases 12..27 (length 123..1196, cipher bytes from the table) are unchanged and keep 16/28.

## Regenerating

    riscv32-esp-elf-objdump -dr libsmartconfig.a   # sc_pack_handle, sc_sniffer_cb, sc_recv_callback,
                                                   # sc_ieee80211_data_extract, sc_add_bss, sc_ciper_type_transfer
    riscv32-esp-elf-objdump -r <each pinned archive> | grep -wE 'sc_ieee80211_data_extract|sc_recv_callback|sc_sniffer_cb|sc_pack_handle'
