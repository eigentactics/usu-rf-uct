<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libsmartconfig no-c3-caller dispositions: anchor-aware re-check (2026-12-19)

## Why

Snowball 06 (`../../../c3-snowball-06/dispositions.json`) gave 14 libsmartconfig bodies the
disposition `no-c3-caller`, from a relocation search that named the body or its `.text.<name>`
section symbol. After the 2026-12-19 anchor audit (`../../anchor-audit/README.md`), which found two
"never written" claims missed by symbol-name scans, those dispositions were re-checked with
`anchorrefs.py`. That tool also matches every local alias in the body's section. The coordinator
asked for the check when `sc_recv_callback_ht40_ctrl` turned out to have no reference anywhere.

## Result

All 21 libsmartconfig entries still classed `linked-reach-unshown` in the ledger already carry a
disposition. This re-check confirms the 14 `no-c3-caller` ones, so nothing is re-classed and no
superseding record is needed.
- The 21 are the 14 below; `sc_cmp_bssid_crc`, `unreachable-on-c3` (snowball 06); and
  `KISS_Find_channel_direct`, `KISS_Init_Glob_Diret`, `TOUCH_Find_sync_ht40` and `sc_set_dst_chan`,
  `rig-gap` (snowball 07, `../dispositions-supersede-06.json`).
- The ledger's `candidate_class` is ledger-reach-01's classification and is never rewritten by a
  disposition. Dispositions live in the snowball records, so these entries correctly keep the
  class `linked-reach-unshown` alongside their recorded disposition.

References to each body from outside its own section, over all 17 pinned archives
(`sdk/c3-radio-archives.sha256`):

| Body | References from outside its own section |
|---|---|
| `sc_wifi_scan_done` (known positive) | 2: `sc_system_init_done` +0x4e/+0x54 (address taken) |
| `esp_smartconfig_get_type` | 0 |
| `esp_smartconfig_internal_set_encrypt` | 0 |
| `ht40_init` | 0 |
| `ht40_lock_channel` | 1: `ht40_scanning_sync_frame` +0xe2 (call) |
| `ht40_scanning_sync_frame` | 1: `sc_recv_callback_ht40_ctrl` +0xbc (call) |
| `sc_get_apinfo_by_ssid` | 0 |
| `sc_get_encrypt_type` | 0 |
| `sc_get_status` | 0 |
| `sc_ht40_get_qos_auth_group_info` | 1: `sc_recv_callback_ht40_ctrl` +0xd0 (call) |
| `sc_ieee80211_aplist_process` | 0 |
| `sc_is_invalid_pkg` | 0 |
| `sc_recv_callback_action` | 0 |
| `sc_recv_callback_ht40_ctrl` | 0 |
| `sc_recv_callback_wps` | 0 |
| `sc_time_elapsed_ms_since` | 0 |
| `set_delay_restart_flag` | 0 |

- The only references are calls inside the ht40 chain. That chain roots in
  `sc_recv_callback_ht40_ctrl`, which nothing references, so it is unreachable as a whole, as
  snowball 06 recorded.
- No ESP-IDF `components/` or `examples/` C file, header, ld script or linker fragment names any of
  the 14.
- Snowball 06 already checked the ROM side (ROM ld scripts and the rev0/rev3/rev101 ELFs).

## Regenerating

The full `anchorrefs.py` output is not shipped: it lists each body's internal branch instructions,
which are a partial retail listing.

    A=$(awk -v r="$IDF_PATH" '{print r"/"$2}' sdk/c3-radio-archives.sha256)
    python3 evidence/c3-snowball-07/anchor-audit/anchorrefs.py sc_wifi_scan_done esp_smartconfig_get_type \
        esp_smartconfig_internal_set_encrypt ht40_init ht40_lock_channel ht40_scanning_sync_frame \
        sc_get_apinfo_by_ssid sc_get_encrypt_type sc_get_status sc_ht40_get_qos_auth_group_info \
        sc_ieee80211_aplist_process sc_is_invalid_pkg sc_recv_callback_action sc_recv_callback_ht40_ctrl \
        sc_recv_callback_wps sc_time_elapsed_ms_since set_delay_restart_flag --json refs.json --archives $A
    # count refs whose section is not .text.<body>; then:
    grep -rlw <body> "$IDF_PATH/components" "$IDF_PATH/examples" --include='*.c' --include='*.h' --include='*.ld' --include='*.lf'
