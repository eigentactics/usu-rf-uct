<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_recv_callback_broadcast 0x27c, 0x2b8 and 0x464 never take their exit arms

Author: a1222-scmesh (fork SC-B), 2026-12-22, for audit A-1222-full (fork sc2 findings). For
independent review. None of these sites is in `tools/infeasible_sites.json` yet; 0x2b8 and 0x464 are in
verify.py's exemption table for this body as unproven, so the strength audit keeps it partial.

Archive: `libsmartconfig.a` sha256 `ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`
(ESP-IDF v6.1.1, esp32c3). Body: sc_broadcast.o `sc_recv_callback_broadcast`; callees in
sc_esptouch_v2.o and sc_ieee80211.o. Offsets are section offsets.

## Claims

| Site | Arm claimed never taken | Condition |
|---|---|---|
| 0x27c a branch when a5 >= (unsigned) s1 (a5 = row+1, s1 = record+2) | taken (to 0x1ea) | row offset >= record length (L1, L2) |
| 0x2b8 a branch when a4 < (unsigned) s7 (a4 = 8, s7 = sc_get_data_index result, u16) | taken (to 0x1ea) | data index > 8 (L3) |
| 0x464 a branch when a5 < (unsigned) a4 (a5 = 310, a4 = (s11 - 1) & 0xffff, s11 = (index + row+2) & 0xffff) | taken (to 0x1ea) | position - 1 > 310 (L3) |

Here "row" is g_config_data + 20 * record+20 (the slot), and the record is the 24-byte block at a0.

## Facts

**F1 (the record).** The body's only caller is sc_recv_callback (+0x46, one relocation), which passes
sp+8: a 24-byte block it zeroes (+0x16 memset) and fills by calling sc_ieee80211_data_extract(frame + 48,
len, type, sp+8) (+0x36), and calls the body only when that returns 1 (+0x40 a branch when a0 != 1).
data_extract returns 1 only on its success path (+0x1ac a0 set to 1), which passes +0xb6 (a branch when len < hdr
exits) and stores record+2 = len - hdr (+0xc6). hdr is 24 or 30 (+0x96/+0x9c), plus 2 or 6 for QoS
(+0xb4, +0x1c8), or 10/16/24 on the other frame-control path (+0x1cc..+0x1e2): at most 36.

**F2 (the length).** sc_recv_callback's len is its a1, from sc_sniffer_cb (+0xa), whose a1 comes from
sc_pack_handle (+0x38: a1 = a5 - 4) only after +0x2c..+0x34 admit a5 in [127, 1200]. sc_pack_handle is
the only caller of sc_sniffer_cb, sc_PackCallback (+0x20) the only caller of sc_pack_handle. So len is
in [123, 1196] and record+2 >= 123 - 36 = 87.

**F3 (row offset).** The only store to a row's byte 1 in an in-domain path is sc_is_sync_frame +0xd2
(the byte store of s11 to a5+1), which stores an entry of `.rodata.sc_fixed_offset` (36, 36, 44, 44, 56, 56, 52, 52,
56, 52). Census: every `sb`/`sh`/`sw` at offsets 0, 1, 20, 21 with a non-sp base in libsmartconfig.a
(the only g_config_data users: sc_broadcast.o, sc_esptouch_v2.o, sc_ieee80211.o, sc_sniffer.o,
sc_ht40.o). The sc_ht40.o writers of cfg+21 (ht40_scanning_sync_frame, sc_ht40_get_qos_auth_group_info)
run only under sc_recv_callback_ht40_ctrl, which nothing references
(`evidence/c3-snowball-07/smartconfig/nocaller-recheck/README.md`). Otherwise the table is zeroed when
allocated or reset (calloc; sc_restart_switch_channel). So row+1 is in {0, 36, 44, 52, 56} < 87.

**F4 (the frame-kind callees).** With s1 = (record+2 - row+1) & 0xffff (+0x280..+0x288), the body calls
sc_data_frame(s1) (+0x28c) and, if non-zero, sc_get_data_index(s1) (+0x29a). Retail (sc_esptouch_v2.o):
- sc_data_frame(x): t = x >> 6; returns 0 when t is even, else ((t & 0xff) < 16).
- sc_get_data_index(x): ((x >> 7) & 15) + 1.

## Lemmas

**L1.** row+1 < record+2 at 0x27c, by F2 and F3. So a branch when row+1 >= (unsigned) record+2 is never taken.

**L2.** (Used by L1.) The record reaching the body is the success-path record of F1.

**L3.** If sc_data_frame(s1) != 0, then t = s1 >> 6 is odd with t & 0xff < 16, so (t & 0xff) is in
{1, 3, ..., 15} and m = s1 >> 7 = (t - 1) / 2 has m & 127 <= 7, hence m & 15 <= 7 and the index is in
1..8. So 0x2b8 (a branch when 8 < (unsigned) index) is never taken. Then s11 = index + row+2 (a byte) is in 1..263, and
(s11 - 1) & 0xffff is in 0..262 <= 310, so 0x464 is never taken. This holds for every u16 s1.

## Fixture change

The callees ran as fixture stubs, so cases set the index to 0 and 9 (hand cases 24, 28, 64, 65) with an
s1 that gives 1, and the row offset 10, which F3 excludes. They now run as the retail bodies
(`wave49_callbacks.KEEP_REAL`, from sc_esptouch_v2.o; also sc_group_frame, sc_start_frame,
sc_get_group_index), and the hand cases choose the packet length that gives the frame kind they name,
with row offset 36 (`case_families/wave49.py`, `_bc_case`). The length-5 case is labelled
(`domain_overrides.json`). Regrade: 46/55 -> 43/55; the three new one-way sites are the ones above.
