<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# g_ic+436..+439 (wpa_funcs table pointer): bounding the INDEXED rows (review 71 follow-up)

Author: claude/a1222-n80, 2026-12-22. Input: review 71's globflow run for target g_ic:436-439
(libnet80211 + ROM rev3/rev101, the authors' `globflow.py` unchanged). It reports 2 STORE (register
+0x16, unregister +0x28), 12 BULK, 13 INDEXED, 30 ESC_EXT, 84 ESC_IND and 2 ESC_MEM rows. The
coordinator reopened review 53's g_ic+436 fact until the INDEXED rows are bounded away from
+436..+439. That fact underpins:
- approved site 0x618;
- PROOF-a1222-scan-profile-slots;
- PROOF-a1222-scan-profile-tablenull;
- PROOF-a1222-softap-config §2.

**Result: not closed.** 6 of 13 INDEXED rows are bounded away by register and ESP-IDF source facts.
The other 7 reduce to heap-field or table-cell lemmas, which are points-to debt
(`../pointsto/DEBT-pointsto.md`). One BULK row also needs a bound (below). Until those close, the
four documents above stay conditional, and so does approved site 0x618 (per the coordinator's note:
pending, it drops only if the check fails).

## INDEXED rows

The targets that matter are byte offsets 436..439. "Slot k of the +320 table" means the word at
g_ic + 320 + 4k, and +436 is slot 29.

| # | Row | Index source | Bound | Status |
|---|---|---|---|---|
| 1 | ieee80211_mt_key_clear_mask +0x1e | target g_ic + 4·(a0+112) + 8; a0 is `lbu` at both call sites (libespnow mt_clear_lmk +0x18, mt_set_lmk +0x4c; census: those 2 calls only) | a0 ∈ 0..255 ⇒ target ≥ +456 | **closed** |
| 2 | ieee80211_mt_key_set_mask +0x1a | same | same | **closed** |
| 3 | ieee80211_set_appie +0x13a | entry `bgeu 10,a0` (+0x1c, unsigned) dominates the .L1618 path; s0 = entry a0, s1 = g_ic | target ≤ +94; the path's word stores reach ≤ +84 | **closed** |
| 4 | wifi_station_set_config_local_2 +0x456 | target g_ic + 750 + s3; s3 = entry a1 (`mv s3,a1` +0xc, not rewritten before +0x456); 2 call sites in wifi_set_config_process pass a byte (+0x548 `lbu`; +0x4ec s8 after `zext.b` at +0x362/+0x3f4) | target ≥ +750 | **closed** (reviewer: confirm every path to +0x4ec passes a zext) |
| 5 | esp_wifi_set_ap_key_internal +0x66 | slot (a2+1) & 0xff of the +320 table, on the multicast path (bit 0 of addr[0]) with alg 0 | a2 is ESP-IDF's key index: wpa_auth.c GN ∈ {1,2} (2620–2621, swapped at 2752), GN_igtk ∈ {4,5} (2623–2624, 2756), and 0 for pairwise calls. The only caller is wpa_auth.c:225. So the slot is ≤ 6 (≤ +344) | **closed** |
| 6 | esp_wifi_set_ap_key_internal +0x66 (second abstract base) | same store | same | **closed** |
| 7 | cnx_node_alloc +0xee | slot node+308 (byte, re-read after ic_del_key and a free) | the store at +0xb8 writes s0+7 with s0 ≤ max connections (≤ 15) ⇒ slot ≤ 22. Other `sb …,308(` stores exist on other objects (scan BSS records, STA node); classing them needs the node points-to lemma | open (node points-to) |
| 8 | cnx_node_remove +0x98 | slot node+308 | as row 7 | open (node points-to) |
| 9 | hostap_recv_mgmt +0xafc | slot node+308 | as row 7 | open (node points-to) |
| 10 | ieee80211_set_tim +0x4a | byte +431 + ((ni+38 AID) >> 3); +436..+439 needs AID 40..71 | AID bound is a heap field (ni+38, many offset-38 stores on other objects) | open (node points-to) |
| 11 | ieee80211_set_tim +0x66 | same | same | open (node points-to) |
| 12 | ieee80211_ccmp_decrypt +0x194 | store to key + 8 + 8·tid, where the key is a pointer loaded from a +320-table cell (callers: slot node+308) and tid = ieee80211_gettid ∈ 0..17. The g_ic base comes from globflow's abstraction of cell contents | needs a cell-content lemma: +320-table cells hold only heap key/node objects or NULL | open (table-cell lemma) |
| 13 | ieee80211_ccmp_decrypt +0x196 | same, +12 | same | open (table-cell lemma) |

## BULK rows

- 10 of 12 have constant destinations and lengths that do not cover +436:
  - wifi_init_process memset(g_ic, 0, 760) covers +436 but writes 0, and runs inside esp_wifi_init
    before the register call.
- scan_profile_check +0x640: g_ic+492, length 5 or 13 (approved 0x618 argument).
- wifi_connect_process +0x2b6: g_ic + 720 + 6·index.
- **One row in the scan path:** a string copy whose abstract destination range reaches +436. Its
  bound sits in a private-lead-adjacent area and is not analysed in tracked text: held (private);
  see coordinator.

## ESC rows

30 ESC_EXT, 84 ESC_IND and 2 ESC_MEM, the same classes as CENSUS-g_ic.md. They are not triaged here.

## Reproduce

Review 71's `rungf1.sh` (globflow, target g_ic:436-439). The row facts above come from
`objdump -dr --disassemble=<fn>` of the pinned libnet80211.a and libespnow.a, and from ESP-IDF
v6.1.1 `components/wpa_supplicant/src/ap/wpa_auth.c`.
