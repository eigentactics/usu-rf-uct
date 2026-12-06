# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""NULL arguments for the bttyped lane's generic cases (arity-crossarchive-01/bttyped).

Rules in arity_null_args.py. A parameter is listed when it became a pointer in the catalog (so the
generic cases pass a buffer) and retail tests it against zero and handles NULL on every path the
generic cases take. Each entry cites objdump -dr of the pinned archive.

libsmartconfig (wave49's force_ptr_args passed a buffer, never NULL; null_faults.py: no retail
fault with these NULLs):
- sc_set_key a0 (the key): `beqz a0` at 0xa goes to the log-and-return-ESP_FAIL path (.L5)
  without loading through it.
- sc_decode_data a2: `beqz a2` at 0x2 returns 0 before the tail call to sc_decode_data.part.0.
- esp_smartconfig_start_local a0 (the config): `bnez a0` at 0x14; NULL logs and returns 258
  (ESP_ERR_INVALID_ARG).
- sc_ieee80211_data_extract a0 (the frame): `beqz a0` at 0x32 returns 0 (.L55).
- KISS_Deal_with_ht20 a1: `bnez a1` at entry; NULL tail-calls KISS_Find_channel(a0).

Left out:
- esp_smartconfig_get_rvd_data a0 and sc_add_bss a0: targets._w49_branch_overrides already
  builds their arguments by hand, with NULL in one case (get_rvd_data case 3, sc_add_bss case 0),
  so raw_list is not used.
- sc_wifi_scan_done a0: with NULL in the generic cases, retail reaches the scan-list branch at
  0x120 (`bgeu a4,a3`) with only one outcome, and the verifier refuses the fixture (deferred.json, "null").
"""

NULL_ARGS = {
    "sc_set_key": (0,),
    "sc_decode_data": (2,),
    "esp_smartconfig_start_local": (0,),
    "sc_ieee80211_data_extract": (0,),
    "KISS_Deal_with_ht20": (1,),
}

NULL_CASES_BY_BODY = {}

PTR_FILL = frozenset()
