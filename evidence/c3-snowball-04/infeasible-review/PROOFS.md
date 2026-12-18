<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Infeasibility proofs: libwapi one-way-in-domain sites (C3 snowball 04)

Reviewed: infeasible-review-03 (REVIEW.md): 17 of 18 approved (approved-sites.txt). Rejected:
wapi_sm_wpi_crypt.part.0 0x42, the loop-top test, which runs both ways with length 16 (a case now
covers it); the dead site there is 0x48, the byte-tail loop (16 & 15 = 0), to be submitted separately.
The proof text below is as submitted, with the additions the reviewer asked for at the end.

Author: C3 snowball lane (claude/c3-reach), 2026-12-18. Branch commit 258bfb6f on main f53ff696.
Policy: tools/infeasible_sites.json (a proof reviewed by someone other than its author).
Archives: evidence/archives.sha256 (pinned libwapi.a 75c66b36, libnet80211.a ce1d11b7).
Retail disassembly: evidence/retail-asm/<function>.asm (objdump -dr of the pinned archives).
Caller search: evidence/reloc-search.txt, from scripts/reloc_search.py (every relocation, in every
section of the 17 pinned C3 archives, naming the body or its own section; known data-table
positives sms4_encap in .data.sms4 and wapi_get_bssid in .text.wapi_sm_init are found).

## Domain

> After esp_wifi_init() has returned ESP_OK, where every esp_wifi_init() call since the last chip
> reset passed ESP-IDF's default, unmodified OS adapter (WIFI_INIT_CONFIG_DEFAULT: osi_funcs =
> &g_wifi_osi_funcs) and ESP-IDF's default, unmodified crypto table (WIFI_INIT_CONFIG_DEFAULT:
> wpa_crypto_funcs = g_wifi_default_wpa_crypto_funcs, which esp_supplicant's crypto_ops.c defines
> with hmac_sha256_vector = hmac_sha256_vector).

The second clause is the coordinator's wpa_crypto_funcs clause (2026-12-18), worded like the OS
adapter one. It is used by one site only (wapi_mk_mic 0x2c). Concurrency is not excluded: a
callback running while wapi_sm_deinit has cleared gWapiSm but not yet unregistered the table is in
the domain (no proof below relies on gWapiSm being set at a callback's entry).

## Who calls what (shared facts)

F1. The g_ic+0x274 callback table. wapi_sm_init (+0x74..+0xb8) stores, in the block it passes to
ieee80211_register_wapi_cb: slot 0 wapi_sm_rx_pkt, 4 wapi_parse_wapi_ie, 8 wapi_set_assoc_wapi_ie,
12 wapi_set_ap_wapi_ie, 16 wapi_set_bssid, 20 wapi_sm_notify_assoc, 24 wapi_derive_base_key.
reloc-search: each of these bodies' addresses is taken only there (HI20/LO12 in
.text.wapi_sm_init). ieee80211_register_wapi_cb is called only from wapi_sm_init.
Every access to g_ic+0x274 in libnet80211 is `lw/sw x, 628(y)` (13 instructions; libespnow and
libpp are the only other archives relocating against g_ic and have no 628(...) access):
- ieee80211_parse_wapi +0x30 -> slot 4 called at +0x46; +0x4a -> slot 12 called at +0x58
- scan_add_ssid_do.constprop.0 +0x1b8 -> slot 4 called at +0x1ce
- ieee80211_assoc_req_construct +0x13c (non-NULL test only); +0x39e -> slot 8 called at +0x3aa
- sta_rx_eapol +0x18e -> slot 0 called at +0x1ac
- ieee80211_sta_new_state +0xe7c -> slot 20 at +0xe86; +0xe88 -> slot 24 at +0xea0
- cnx_connect_op +0xd0 -> slot 16 at +0xde; cnx_sta_leave +0x144 -> slot 16 at +0x156
- ieee80211_register_wapi_cb / ieee80211_unregister_wapi_cb: the table pointer itself.

F2. The sm->ops block (sm[0]). wapi_sm_init allocates it and stores set_key at +4, get_bssid at +8,
ether_send at +12 (+0xc4..+0xd6); nothing else writes it. Every `lw x, 8(y)` in libwapi was
listed (24 hits); the ones that load ops+8 and call it: wapi_txcb +0x40/+0x42,
wapi_check_addid +0x6/+0x16, wapi_unicast_1_3 +0x98/+0x9a and +0x2a2/+0x2a4,
wapi_process_packet_type +0x38e/+0x394 and +0x5de/+0x5e0.

## Proofs

### wapi_get_bssid 0x4 (src NULL), 0x6 (dst NULL)
Callers: only through ops+8 (F2; reloc-search: address taken only in wapi_sm_init). At each of the
six call sites a0 is the register the caller just dereferenced to fetch ops (`lw a5,0(R)` then
`mv a0,R` or a0 itself), so a0 != NULL; a1 is `addi a1,sp,N` (sp+152, sp+4, sp+40, sp+40, sp+8,
sp+32). Neither NULL arm is reachable.

### wapi_set_bssid 0xc (bssid NULL with gWapiSm set)
Callers: slot 16 only (F1). cnx_connect_op +0xda: a0 = s0 + 4 where s0 = the function's a0, already
dereferenced at +0x86 (lbu a0,308(s0)); a NULL s0 faults there, and s0 + 4 is not 0 for a valid
pointer. cnx_sta_leave +0x14e..+0x152: a0 = &ieee80211_ethbroadcast. The NULL arm is unreachable.

### wapi_parse_wapi_ie 0x14 (out NULL)
Callers: slot 4 only (F1). ieee80211_parse_wapi +0x40: a2 = sp+4. scan_add_ssid_do +0x1c6:
a2 = sp+108. Unreachable.

### wapi_set_assoc_wapi_ie 0x14 (ie NULL)
Callers: slot 8 only (F1): ieee80211_assoc_req_construct +0x3a8, a0 = lw 4(sp), the frame write
pointer. 4(sp) is first set at +0x20c from s11 + 4 after the stores `sh s6,0(s11)` and
`sh a5,2(s11)` (+0x1fc, +0x208), which fault for s11 = NULL; every later value is the return of an
IE writer called with the previous value (frm advanced past what it wrote, e.g. +0x34a) or the
previous value plus an IE length (+0x37e, +0x3ae). So a0 != NULL at +0x3aa. Unreachable.

### wapi_mk_mic.constprop.0.isra.0 0x2c (hmac_sha256_vector NULL)
a6 = wpa_crypto_funcs.hmac_sha256_vector (+0x28, lw a6,8(a5), a5 = &wpa_crypto_funcs).
wpa_crypto_funcs (libnet80211 .bss) is written only by wpa_crypto_funcs_init, a 52-byte memcpy
from esp_wifi_init's wifi_init_config_t.wpa_crypto_funcs (evidence/retail-asm/wpa_crypto_funcs_init.asm);
the other 9 functions that relocate against it load fields (evidence/wpa_crypto_funcs_users.txt).
In the domain that source is g_wifi_default_wpa_crypto_funcs, whose hmac_sha256_vector is
hmac_sha256_vector (non-NULL). Unreachable in the domain.

### wapi_sm_set_assoc_wapi_ie_default 0x34, 0x11e, 0x14a, 0x150
Callers: reloc-search: one, R_RISCV_CALL in wapi_set_assoc_wapi_ie (+0x20), with a2 = sp+12 where
+0xc/+0x12 store 32 (li a5,32; sw a5,12(sp)). So capacity = 32 >= 24: 0x34's < 24 arm is
unreachable. The IE written is fixed: header 6 bytes, AKM suite 4, unicast count 2 and suite 4,
group suite 4, capabilities and BKID count 4 = 24 on every path reaching 0x11e (the AKM and cipher
checks return -1 before writing anything variable). So written = 24: 0x11e's written > capacity
(24 > 32) arm, 0x14a's negative arm and 0x150's != 24 arm are unreachable.

### wapi_sm_wpi_crypt.part.0 0x42 (another full 16-byte block)
Callers: reloc-search: wapi_sm_wpi_encrypt and wapi_sm_wpi_decrypt. wapi_sm_wpi_decrypt has no
caller (coordinator ruling no-c3-caller, evidence/c3-snowball-04/dispositions.json).
wapi_sm_wpi_encrypt's only caller is wapi_process_packet_type (+0x54e, li a2,16 at +0x54a), and it
passes a2 through. With length 16 the loop runs one block and 0x42's back edge (off != full) is
never taken. Unreachable.

### wapi_derive_base_key 0x2e (hex_mode non-NULL), 0x7e (hexstr2bin outcome)
Callers: slot 24 only (F1): ieee80211_sta_new_state +0xea0 with `li a1,0` at +0xe9e. So s3 = 0:
0x2e is always not taken; 0x7e lies on the hex path (+0x5c onward) and is never executed.

### wapi_sm_set_param 0x0 (sm NULL), 0xc (id 0), 0x14 (id > 3)
Callers: reloc-search: three R_RISCV_CALLs, all in wapi_parse_wapi_ie (+0x2e, +0x3c, +0x4a), with
a0 = s2 = gWapiSm loaded once at +0xe and tested at +0x24 (beqz s2 skips all three), and a1 = 3, 1, 2
(li at +0x2a, +0x38, +0x46). Unreachable: sm NULL, id 0, id > 3.

### wapi_sm_set_ap_wapi_ie 0x3a (ie NULL), 0x3e (len 0)
Callers: reloc-search: one, the tail call in wapi_set_ap_wapi_ie, which passes its own (a0, a1) as
(a1, a2) (+0x4 mv a2,a1; +0x6 mv a1,a0) with a0 = gWapiSm. wapi_set_ap_wapi_ie's callers: slot 12 only (F1): ieee80211_parse_wapi +0x58 with
a0 = lw 56(s1) (the IE) and a1 = s2 (its length). +0x6/+0xe loaded the same word (lw a0,56(a0)) and returned on NULL;
between +0xe and +0x54 only the slot-4 call runs, and wapi_parse_wapi_ie writes its out buffer
(sp+4) and sm, never the profile. s2 = ie[1] + 2 with ie[1] >= 20 (+0x1e..+0x24 return when
ie[1] <= 19), so len >= 22. Unreachable: ie NULL, len 0.

## Additions after review (the approvals rely on these)

1. Unstated assumptions: a load from address 0 traps on the ESP32-C3 (so "dereferenced before" means
   non-NULL afterwards); there are no out-of-tree callers of libwapi's undeclared wapi_sm_* globals;
   no heap corruption is assumed.
2. Stronger arguments from the reviewer:
   - wapi_sm_set_ap_wapi_ie: s1 in ieee80211_parse_wapi is sta_recv_mgmt's stack object (sp+48), so
     no other task writes the IE word between the check at +0xe and the reload at +0x54.
   - wapi_mk_mic: wpa_crypto_funcs_init is called unconditionally at wifi_init_process +0xd4.
   - wapi_sm_set_assoc_wapi_ie_default 0x11e: follows from 0x34 (capacity >= 24) and written = 24.
3. ROM: the reviewer checked the esp32c3 rev0/rev3/rev101 ROM ELFs for callers and stores; nothing.
