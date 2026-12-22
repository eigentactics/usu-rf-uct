<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Escape residue of the g_ic census (premise E of PROOF-wcp-gic116.md)

Author: n80-proofs2, 2026-12-21. For review together with PROOF-wcp-gic116.md.

The `globflow.py` census of `g_ic` (libnet80211 + ROM ld names; [census-p2.txt](census-p2.txt))
reports 30 escape groups. They are 81 distinct (site, register) rows. The rows are identical for
the targets `g_ic:116-119` and `g_ic:509-509`. In each row, a `g_ic`-derived address sits in a
register at a call outside libnet80211, or at a function-pointer call or jump.

For a row to be harmless to a window, the callee must not write `g_ic`+116..119 (or +509)
through that address from another task, either during the call or later through a retained
copy. The classes below settle 79 of the 81 rows; 2 stay open.

## Classes

| Class | Meaning | Evidence |
|---|---|---|
| NL | The register is not read by the callee: it is dead at the callee's entry | `livein.py`: interprocedural backward liveness over the 17 archives. ROM-bound names are analysed on their rev0/rev3/rev101 ROM bodies (union). OS-adapter slot calls use the slot's parameter count (`osi_arity.txt`). `wifi_log`'s variadic registers count as formatted only. [livein-esc.txt](livein-esc.txt) has the controls: real arguments come out LIVE; with ROM bodies or slot arities withheld, the rows turn LIVE |
| NR | ROM-bound callee that sets the register before any read in every revision | `livein.py` ROM mode. `__ctzsi2` (ROM libgcc, not in the archives) by reading: `neg a5,a0` first; a pure function of a0 that writes no memory |
| NS | OS-adapter or callback slot whose prototype does not take the register | `osi_arity.txt` (slot 176 `_free(p)`, 84 `_mutex_lock(m)`); `wpa_funcs`+48 `wpa_ap_rx_eapol(hapd, sm, data, len)` (esp_wifi_driver.h) |
| NJ | `jr` into the function's own jump table: a switch, not a call | the jump table's entries are labels of the same function |
| T | An `ETSTimer` inside `g_ic` (+588 or +700) passed to an OS-adapter timer slot | `ets_timer_*` (esp_timer/src/ets_timer_legacy.c) write only the 20-byte `ETSTimer` (rom/ets_sys.h:179). `esp_timer_create` keeps the callback and its argument, which is 0 at every `setfn` here, never the `ETSTimer` address |
| M | Slot 220 `_read_mac(addr, type)` with addr = `g_ic`+520/+526 | type 0/1 are 6-byte MACs (esp_mac.h:22..23): writes +520..+531 only |
| V | Variadic argument of `wifi_log` or `sprintf` | formatted only. No `%n` occurs in the strings of the 17 pinned archives; the scan's regex finds `%d` 1716 times and finds `%n`/`%hhn` in a test string |
| R | The callee reads through the address and keeps no copy of it | read by hand: `ic_set_mac` → `hal_mac_set_addr` (byte loads; MMIO stores) and a `memcpy` source; `ic_set_bssid` → `hal_mac_set_bssid` (byte loads; MMIO stores at 0x6003xxxx); `ic_set_vif` (only a `memcpy` source, +0x7c); `ic_set_key` → `wDev_Insert_KeyEntry` → `hal_crypto_set_key_entry` (only a `memcpy` source). None of these is ROM-bound |
| K | Not linked in the default build | `ftm_initiator_cleanup` is replaced by ESP-IDF's stub (wifi_init.c:600; COORDINATOR-NOTES 2026-12-21 FTM rulings) |
| P | A loaded pointer of unknown provenance, passed in a function that runs only on ppTask, to a callee that keeps no copy | the function's roots (`cg.py ctx`) are all ppTask classes from PROOF-started §C. Corollary P1 (one ppTask instance at a time) then excludes overlap with a window on ppTask that runs no application code |
| O | Open | see the end (none left after review 68) |
| F | `_free` (Lemma F) | [../ptapply/PROOF-esc-free.md](../ptapply/PROOF-esc-free.md) |
| W | cipher write-back: writes `g_ic`+572..579 only | [../ptapply/PROOF-esc-crypto_encap.md](../ptapply/PROOF-esc-crypto_encap.md) |

## Rows

| Function | Site | Kind | Callee / via | Reg | g_ic offsets (tool) | Class | Why |
|---|---|---|---|---|---|---|---|
| `cnx_node_alloc` | 0xc2 | ESC_EXT | ic_del_key | a5 | [420, 420] | NL | `ic_del_key`: a5 dead |
| `esp_wifi_set_ap_key_internal` | 0x6c | ESC_EXT | ic_del_ptk_and_gtk_alg | a5 | [0, 0] | NL | `ic_del_ptk_and_gtk_alg`: a5 dead |
| `hostap_input` | 0x52e | ESC_EXT | ic_ebuf_recycle_rx | a5 | [0, 0] | NR | `ic_ebuf_recycle_rx` is ROM-bound; every revision sets a5 (`lui a5`) before use |
| `ht_recv_action_ba_addba_response` | 0x15a | ESC_EXT | ic_ampdu_op | a5 | [0, 0] | NL | `ic_ampdu_op`: a5 dead (register fact only; no frame content involved) |
| `ieee80211_ampdu_age_all` | 0x42 | ESC_EXT | __ctzsi2 | a5 | [0, 0] | NR | `__ctzsi2` (ROM libgcc): pure function of a0, `neg a5,a0` first |
| `ieee80211_ampdu_age_bss.isra.0` | 0x58 | ESC_EXT | __ctzsi2 | a5 | [0, 0] | NR | as above |
| `ieee80211_construct_action_vendor_spec` | 0x256 | ESC_EXT | ic_get_default_sched | a3 | [0, 0] | NL | `ic_get_default_sched`: a3 dead |
| `ieee80211_freedom_deinit` | 0xa | ESC_EXT | pp_unregister_tx_cb | a5 | [448, 448] | NL | `pp_unregister_tx_cb`: a5 dead |
| `ieee80211_freedom_init` | 0x14 | ESC_EXT | ic_register_tx_cb | a5 | [448, 448] | NL | `ic_register_tx_cb`: a5 dead |
| `ieee80211_hostapd_beacon_txcb` | 0x38 | ESC_EXT | ic_get_next_tbtt | a3 | [0, 0] | NL | `ic_get_next_tbtt`: no live argument |
| `ieee80211_ioctl_process` | 0x9a | ESC_EXT | pm_wake_up | a4 | [0, 0] | NL | `pm_wake_up`: no live argument |
| `ieee80211_output_raw_process` | 0x30 | ESC_EXT | ic_ebuf_recycle_tx | a5 | [0, 0] | NR | `ic_ebuf_recycle_tx` ROM-bound; `lui a5` first in every revision |
| `ieee80211_sta_disconnect` | 0x32 | ESC_EXT | pm_wake_up | a0 | [700, 700] | NL | `pm_wake_up`: no live argument |
| `ppInstallKey` | 0x40 | ESC_EXT | ppClearRxFragment | a6 | [492, 492] | NL | `ppClearRxFragment`: no live a6 |
| `ppInstallKey` | 0x7c | ESC_EXT | ic_del_key | a6 | [492, 492] | NL | `ic_del_key`: a6 dead |
| `ppInstallKey` | 0xbc | ESC_EXT | ic_set_key | a5 | [492, 492] | R | `ic_set_key` → `wDev_Insert_KeyEntry` (+0x26 s3=a5) → `hal_crypto_set_key_entry` (+0x1a s1=a1): only a `memcpy` source |
| `wifi_ant_update` | 0x70 | ESC_EXT | ant_dft_cfg | a5 | [0, 0] | NL | `ant_dft_cfg`: a5 dead |
| `wifi_destroy_softap` | 0x86 | ESC_EXT | ic_set_interface | a5 | [0, 0] | NL | `ic_set_interface`: a5 dead |
| `wifi_destroy_sta` | 0x9a | ESC_EXT | ic_set_interface | a5 | [0, 0] | NL | `ic_set_interface`: a5 dead |
| `wifi_hw_stop` | 0x11e | ESC_EXT | pm_disconnected_stop | a4 | [0, 0] | NL | `pm_disconnected_stop`: no live argument |
| `wifi_hw_stop` | 0x128 | ESC_EXT | ic_mac_deinit | a4 | [0, 0] | NR | `ic_mac_deinit` ROM-bound; a4 set before use in every revision |
| `wifi_rf_phy_disable` | 0x54 | ESC_EXT | ic_mac_deinit | a3 | [0, 0] | NR | `ic_mac_deinit` ROM-bound; a3 set before use |
| `wifi_set_default_ssid` | 0x44 | ESC_EXT | sprintf | a5 | [0, 0] | V | `sprintf(nvs+876, fmt, a2, a3, a4)`: a5 not a format argument; no `%n` |
| `wifi_set_rx_policy` | 0x10a | ESC_EXT | ic_set_mac | a1 | [520, 520] | R | `ic_set_mac` (idx ≤ 3): `hal_mac_set_addr` loads 6 bytes; `memcpy` source |
| `wifi_set_rx_policy` | 0x118 | ESC_EXT | ic_set_bssid | a1 | [520, 520] | R | `ic_set_bssid` → `hal_mac_set_bssid`: loads 6 bytes, stores only MMIO 0x6003xxxx |
| `wifi_set_rx_policy` | 0x3c | ESC_EXT | ic_set_mac | a1 | [526, 526] | R | `ic_set_mac`, as above |
| `wifi_set_rx_policy` | 0x4e | ESC_EXT | ic_set_mac | a1 | [520, 520] | R | `ic_set_mac` |
| `wifi_set_rx_policy` | 0x84 | ESC_EXT | ic_set_mac | a1 | [526, 526] | R | `ic_set_mac` |
| `wifi_set_rx_policy` | 0x92 | ESC_EXT | ic_set_bssid | a1 | [526, 526] | R | `ic_set_bssid` |
| `wifi_softap_start` | 0xb6 | ESC_EXT | ic_set_vif | a2 | [520, 520] | R | `ic_set_vif`: the pointer (s4) is only a `memcpy` source (+0x7c) |
| `wifi_sta_change_mac_internal` | 0x90 | ESC_EXT | ic_set_mac | a1 | [526, 526] | R | `ic_set_mac` |
| `wifi_station_start` | 0x7e | ESC_EXT | ic_set_vif | a2 | [526, 526] | R | `ic_set_vif` |
| `_do_wifi_stop` | 0x64 | ESC_IND | via a5 | a0 | [700, 700] | T | slot 228 `_timer_disarm(g_ic+700)` |
| `_do_wifi_stop` | 0x7a | ESC_IND | via a5 | a0 | [700, 700] | T | slot 232 `_timer_done(g_ic+700)` |
| `ap_rx_cb` | 0x1e | ESC_IND | jr a6 | a5 | [0, 0] | NL | tail jump through `net80211_funcs`+132 (only filled with `hostap_input`); a5 dead at `hostap_input` entry |
| `cnx_node_alloc` | 0xe0 | ESC_IND | via a4 | a0 | [420, 420] | P | slot 176 `_free(a0)`; a0 is a pointer loaded from the key table; `cnx_node_alloc` runs only on ppTask |
| `cnx_node_alloc` | 0xe0 | ESC_IND | via a4 | a5 | [320, 1340] | NS | slot 176 `_free` takes a0 only |
| `cnx_node_remove` | 0x88 | ESC_IND | via a4 | a0 | [420, 420] | P | slot 176 `_free(a0)`, loaded pointer; ppTask only |
| `cnx_node_remove` | 0x88 | ESC_IND | via a4 | a5 | [320, 1340] | NS | slot 176 `_free` takes a0 only |
| `esp_wifi_set_ap_key_internal` | 0x64 | ESC_IND | via a5 | a0 | [304, 304] [420, 420] | P | `_free(a0)` with a0 loaded from the key table. [CONTEXT-census.md](CONTEXT-census.md) §1 shows the function runs only on ppTask (subject to its slot scans and, after the §4 census, one residual: the libpp wdev/pp-timer callbacks reaching `pm_mesh_set_next_tbtt`), so no index bound is needed |
| `esp_wifi_unregister_wpa2_cb_internal` | 0x24 | ESC_IND | via a5 | a4 | [0, 0] | NS | slot 176 `_free` takes a0 only |
| `esp_wifi_unregister_wpa_cb_internal` | 0x24 | ESC_IND | via a5 | a4 | [0, 0] | NS | slot 176 `_free` takes a0 only |
| `free_bss_info` | 0x32 | ESC_IND | via a5 | a4 | [304, 304] | NS | slot 176 `_free` takes a0 only |
| `free_bss_info` | 0x40 | ESC_IND | via a5 | a4 | [304, 304] | NS | slot 176 `_free` takes a0 only |
| `free_bss_info` | 0x54 | ESC_IND | jr a5 | a0 | [304, 304] | F | `_free(bss)`: Lemma F, `_free` writes only heap memory or aborts on a pointer into `g_ic`; invalid frees are W-FREE-INVALID ([../ptapply/PROOF-esc-free.md](../ptapply/PROOF-esc-free.md), review 68) |
| `free_bss_info` | 0x54 | ESC_IND | jr a5 | a4 | [304, 304] | NS | slot 176 `_free` takes a0 only |
| `ftm_initiator_cleanup` | 0x2a | ESC_IND | via a5 | a3 | [750, 750] | K | replaced by the ESP-IDF stub in the default build (wifi_init.c:600; 2026-12-21 FTM rulings) |
| `ftm_initiator_cleanup` | 0x2a | ESC_IND | via a5 | a4 | [1, None] [2, None] [3, None] [4, None] [5, None] [6, None] [7, None] [8, None] | K | as above |
| `ftm_initiator_cleanup` | 0x8c | ESC_IND | via a5 | a3 | [750, 750] | K | as above |
| `ftm_initiator_cleanup` | 0x8c | ESC_IND | via a5 | a4 | [1, None] [2, None] [3, None] [4, None] [5, None] [6, None] [7, None] [8, None] | K | as above |
| `hostap_input` | 0x682 | ESC_IND | via a4 | a5 | [0, 0] | NS | `wpa_funcs`+48 = `wpa_ap_rx_eapol(hapd, sm, data, len)`: a0..a3 only |
| `hostap_recv_mgmt` | 0xaec | ESC_IND | via a4 | a0 | [420, 420] | P | slot 176 `_free(a0)`, loaded pointer; ppTask only (`hostap_input`) |
| `hostap_recv_mgmt` | 0xaec | ESC_IND | via a4 | a5 | [320, 1340] | NS | slot 176 `_free` takes a0 only |
| `ieee80211_ampdu_start_age_timer` | 0x5a | ESC_IND | via a5 | a0 | [588, 588] | T | slot 240 `_timer_arm_us(g_ic+588)` |
| `ieee80211_ampdu_stop_age_timer.isra.0` | 0x26 | ESC_IND | jr a5 | a0 | [588, 588] | T | tail slot 228 `_timer_disarm(g_ic+588)` |
| `ieee80211_crypto_decap` | 0x9e | ESC_IND | via a5 | a0 | [304, 304] [420, 420] | P | `key->cipher->decap(key,…)` (key loaded at a node-derived index). The function runs only on ppTask: its direct-call roots are receive dispatch (`sta_rx_cb`, receive slots) and the `ieee80211_ampdu_age_handle` timer. The `net80211_funcs`+96 slot it is stored in has no reader in flash (relocation grep) or ROM (`romslotscan.py`, [rom-n80slots.txt](rom-n80slots.txt); a cross-check, not a census). Cipher decap functions keep no copy of the key pointer |
| `ieee80211_crypto_decap` | 0x9e | ESC_IND | via a5 | a4 | [0, 0] | NL | every filler of cipher slot +20 (`ccmp/tkip/wep/gcmp/sms4_decap`, `.data.*` R_RISCV_32): a4 dead |
| `ieee80211_crypto_encap` | 0x72 (flash, discarded); live body ROM rev3 0x400458fa (rev101 0x40047574) | ESC_IND | via a5 | a0 | [420, 420] | W | `key->cipher->encap(key,…)`: the default image binds the ROM body (esp32c3.rom.ld:907); the five encap callees write only key+152..159 (= +572..579) and keep no copy ([../ptapply/PROOF-esc-crypto_encap.md](../ptapply/PROOF-esc-crypto_encap.md), review 68) |
| `ieee80211_ht_attach` | 0x120 | ESC_IND | via a5 | a0 | [588, 588] | T | slot 236 `_timer_setfn(g_ic+588, ieee80211_ampdu_timeout, 0)` |
| `ieee80211_ht_deattach` | 0x82 | ESC_IND | jr a5 | a0 | [588, 588] | T | tail slot 232 `_timer_done(g_ic+588)` |
| `ieee80211_set_hmac_stop` | 0x1e | ESC_IND | via a5 | a4 | [0, 0] | NS | slot 84 `_mutex_lock` takes a0 only |
| `ieee80211_set_key` | 0x42 | ESC_IND | via a5 | a4 | [320, 416] | NS | slot 176 `_free` takes a0 only |
| `ieee80211_unregister_wapi_cb` | 0x24 | ESC_IND | via a5 | a4 | [0, 0] | NS | slot 176 `_free` takes a0 only |
| `scan_done` | 0x1c8 | ESC_IND | via s4 | a0 | [304, 304] | P | scan-done callback (`jalr s4`); `scan_done` runs on ppTask (roots: ppTask classes; `cnx_obss_scan_timeout` out of domain, 2026-12-19 esp_private ruling; `scan_connect_state` has no referrer) |
| `scan_done` | 0x1c8 | ESC_IND | via s4 | a5 | [304, 304] | P | as above |
| `wifi_deinit` | 0x48 | ESC_IND | via a5 | a0 | [700, 700] | T | slot 228 on `g_ic`+700 |
| `wifi_deinit` | 0x56 | ESC_IND | via a5 | a0 | [700, 700] | T | slot 232 on `g_ic`+700 |
| `wifi_get_user_ie` | 0x1c | ESC_IND | jr a4 | a5 | [0, 0] | NJ | `jr a4` into the function's own `.L286` jump table (a switch, not a call) |
| `wifi_init_process` | 0x96 | ESC_IND | via a5 | a0 | [526, 526] | M | slot 220 `_read_mac(g_ic+526, 0)`: 6 bytes |
| `wifi_init_process` | 0xaa | ESC_IND | via a5 | a0 | [520, 520] | M | slot 220 `_read_mac(g_ic+520, 1)`: 6 bytes |
| `wifi_log` | 0x62 | ESC_IND | via a5 | a7 | [304, 304] | V | variadic argument to the log slot: formatted only; no `%n` in any string of the 17 pinned archives |
| `wifi_set_config_process` | 0x58c | ESC_IND | via a5 | a4 | [533, 533] | NL | `net80211_funcs`+208 = `wifi_softap_set_config`: a4 dead |
| `wifi_set_rmac_timer` | 0x22 | ESC_IND | via a5 | a0 | [700, 700] | T | slot 228 on `g_ic`+700 |
| `wifi_set_rmac_timer` | 0x30 | ESC_IND | via a5 | a0 | [700, 700] | T | slot 232 |
| `wifi_set_rmac_timer` | 0x48 | ESC_IND | via a5 | a0 | [700, 700] | T | slot 236 `_timer_setfn(g_ic+700, sta_set_rmac_restart, 0)` |
| `wifi_set_rmac_timer` | 0x6e | ESC_IND | jr a5 | a0 | [700, 700] | T | tail slot 224 |
| `wifi_set_rmac_timer` | 0x74 | ESC_IND | via a5 | a0 | [700, 700] | T | slot 228 |
| `wifi_set_rmac_timer` | 0x8c | ESC_IND | jr a5 | a0 | [700, 700] | T | tail slot 232 |
| `wifi_set_vnd_ie_process` | 0x130 | ESC_IND | via a5 | a3 | [0, 0] | NS | slot 176 `_free` takes a0 only |
| `wifi_set_vnd_ie_process` | 0x146 | ESC_IND | via a5 | a3 | [0, 0] | NS | slot 176 |
| `wifi_set_wps_cb_process` | 0x28 | ESC_IND | via a5 | a4 | [0, 0] | NS | slot 176 |


## The two rows that were open

Both are settled (review 68, 2026-12-22): `free_bss_info` 0x54 a0 is class F, and
`ieee80211_crypto_encap` 0x72 a0 is class W, re-anchored on the ROM rev3 body that the default image
runs. The rows this census never enumerated (ROM-originated, and one in libespnow) are listed and
classed in [../ptapply/ESCAPES-rom.md](../ptapply/ESCAPES-rom.md). No row of premise E is open.

## Reproduce

```sh
python3 -B livein.py lst --rom romnames.txt --rom-listing lst/rom_rev0.s --rom-listing lst/rom_rev3.s \
  --rom-listing lst/rom_rev101.s ic_del_key:a5 ...      # queries as in livein-esc.txt
python3 -B cg.py lst ctx cnx_node_alloc cnx_node_remove hostap_recv_mgmt scan_done
```
