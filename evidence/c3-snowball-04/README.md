<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 04: libwapi.a

42 bodies outstanding at the start, all `candidate` (`linked-reach-unshown`): 27 `strong`, 15 `partial`.

## Census

`census.json` comes from `tools/caller_census.py --archive libwapi.a`.
- Every body has one external root: `esp_wifi_internal_wapi_init` or `esp_wifi_internal_wapi_deinit`.
  ESP-IDF calls these only from `esp_supplicant_init` and `esp_supplicant_deinit`
  (`components/wpa_supplicant/esp_supplicant/src/esp_wpa_main.c`), and only under
  `CONFIG_ESP_WIFI_WAPI_PSK` (default `n`). The default image links libwapi only through the
  integration `--undefined` pins.
- Inside libwapi, `wapi_sm_init` stores two callback tables, which net80211 calls:
  - one registered with `ieee80211_register_wapi_cb` (`g_ic+0x274`): `wapi_sm_rx_pkt`,
    `wapi_parse_wapi_ie`, `wapi_set_assoc_wapi_ie`, `wapi_set_ap_wapi_ie`, `wapi_set_bssid`,
    `wapi_sm_notify_assoc`, `wapi_derive_base_key`;
  - a second one: `wapi_set_key`, `wapi_get_bssid`, `wapi_sm_ether_send`.
- Every other body is called inside libwapi.

## Dispositions (coordinator ruling, 2026-12-17)

`dispositions.json` records `no-c3-caller` for four bodies: `wapi_neg_complete`, `wapi_sm_get_param`,
`wapi_sm_wpi_calc_mic` and `wapi_sm_wpi_decrypt`. Their ledger entries are unchanged; the coordinator
decides how the ledger records dispositions.

The evidence has two parts:
- the census, which found no callers, no ESP-IDF references and no ROM;
- an independent relocation search, `reloc_search.py`, whose output is `reloc-search.txt`.

`reloc_search.py` runs `readelf -rW` over all 17 ESP32-C3 prebuilt archives in the ESP-IDF tree
(461 objects; the output lists their sha256 prefixes). It counts a relocation as a hit if:
- it is in any section, function-pointer tables in `.data`, `.rodata` and `.srodata` included;
- and its symbol is the body or the body's own section symbol.

None of the four has a hit. The same search finds these controls:
- `sms4_encap`, in net80211's `.data.sms4` cipher table;
- `agg_cli_init`, in `.srodata.bt_mesh_agg_cli_cb` in both libble_mesh builds;
- `wapi_get_bssid`, whose address `.text.wapi_sm_init` takes.
