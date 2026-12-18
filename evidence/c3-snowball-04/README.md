<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 04: libwapi.a

42 bodies outstanding at the start, all `candidate` (`linked-reach-unshown`): 27 `strong`, 15 `partial`.

| | Before | After |
|---|---:|---:|
| `whole` (archive-out reach receipt) | 0 | 37 |
| `no-c3-caller` (coordinator ruling) | 0 | 4 |
| `blocked-wapi-peer` (open debt) | 0 | 1 (`wapi_validate_pdu`) |
| libwapi in the link of the removed images | edited archive | out (`archives.json`) |

Grades: see the end of this file.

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

## Workload (`C3_WAPI_LOCAL=ON`, opt-in)

`targets/esp32c3/baseline/main/ble_wapi_local.c` replaces the BLE workload in the BLE diagnostic image;
Bluetooth is never started. The variant layers `targets/esp32c3/baseline/sdkconfig.wapi`
(`CONFIG_ESP_WIFI_WAPI_PSK=y`), and `check-ble-workload.sh` checks it in the built sdkconfig, so
`esp_supplicant_init`/`deinit` call libwapi's real entry points.
- Wi-Fi STA starts with channel 1 and a 40 quarter-dBm (10 dBm) cap, both read back. Any other
  value fails the run before the station scans.
- The station is configured for WAPI-PSK (authmode threshold `WIFI_AUTH_WAPI_PSK`) with a throwaway
  SSID and PSK.
- It runs one active scan of channel 1 for that SSID. The workload reads only
  `esp_wifi_scan_get_ap_num` and never a scan record: the record getters' C lives outside the
  integration set, and this slice does not pull it in.
- Then it connects. An attempt that ends in `AUTH_EXPIRE` is retried, up to 8 times and for that
  reason only. The retries work around the bench AP's intermittent receive (below); images are
  compared on the outcome, not on the number of tries.
- Once connected, the station holds the association for 8 s, then disconnects.

`tools/ble-board-pair.py --adv-only --pass-marker wapi_local` compares the images' `BLE PASS` steps
and `BLE VALUE` lines: TX cap, channel, scan count, connect outcome.

## Bench peer (`wai_peer.py`)

Our own card (MT7921E) is the peer, on channel 1 with `iw dev IF set txpower fixed 1000` (10 dBm),
and transmits only while a round runs. Captures and logs are filtered to the board's MAC before
anything is written.
- **hostapd** runs an access point with the throwaway SSID. It has open-system authentication and
  `macaddr_acl` limited to the test board.
  - It carries the WAPI-PSK IE (element 68, AKM 00-14-72-02, SMS4 unicast and multicast) as raw
    elements in its beacons, probe responses and association responses.
  - A throwaway static WEP key is configured only so that hostapd sets the Privacy capability bit.
    Without that bit the station reports reason 210 (no AP with compatible security). No frame of
    the exchange uses the key.
- **WAI** (ethertype 0x88B4) runs on a monitor interface on the same card: it injects the AE's frames
  and receives the station's. The AE sends:
  - the unicast key negotiation request, then checks the station's response (MIC over the MAK);
  - the confirmation;
  - the multicast key announcement, with the NMK SMS4-OFB-encrypted under the KEK;
  - then it checks the station's announcement response.
  - SMS4's S-box is read from the pinned `libwapi.a` at run time, and `--self-test` checks it
    against the published SM4 vector.
- **Bench limits.** Without the monitor interface, the MT7921E AP never received the station's
  authentication frame. A monitor capture showed the frame on air (open system, seq 1). With the
  monitor interface, about half of the station's boots still go unanswered for every retry. Hence
  the `AUTH_EXPIRE` retry, and rounds that are repeated until every image connects.
  - Rounds `snowball-04-wapi-ao-C-230716`, `-231445` and `-232215` had at least one image that
    never connected. They are diagnostics, and no receipt comes from them.

## Rounds (archive-out, receipts)

Every image was built with `C3_ARCHIVE_OUT=libwapi.a`. The audits passed on both removed builds:
- archive-out libwapi OUT;
- 1,487 linked ledger bodies, 0 retail-owned;
- 0 retail Wi-Fi/PHY/coex code bytes and 0 retail input sections;
- data-verify, bt-regions and graded-built.

| Round | Peer | Images | Reached (traced) |
|---|---|---|---|
| `wapi-sta-hostapd-trace-20261217T220119` | hostapd with the IE only; the station scans, parses and times out in auth | retail, removed-plain, removed-traced: passed, identical markers | 12: init/deinit, `wapi_sm_init`/`deinit`, `wapi_sm_set_own_addr`, the IE parse path, `wapi_set_ap_wapi_ie`/`wapi_sm_set_ap_wapi_ie`, `wapi_set_bssid` |
| `wapi-sta-wai-trace-20261217T232929` | hostapd plus the WAI AE; every image associated and completed both key exchanges, and every MIC checked | retail, removed-plain, removed-traced: passed, identical markers (`connected=1`) | 25 more: association IE, BK derivation, unicast negotiation (1/3, 3/3), multicast announcement (SMS4-OFB decrypt), `wapi_set_key`, `wapi_txcb` (from ROM) and `wapi_supplicant_key_neg_complete` |

`wapi_validate_pdu` runs only on a fragmented WAI packet's later fragments, and the peer sends none.
It is recorded as `blocked-wapi-peer` in `dispositions.json`. `wai_peer.py --fragment-11 N` is
there to try it.

## Retail data in C (archive-out)

Five `data_entries` for archive `75c66b36`, graded by `tools/data_verify.py` on the archive-out
build:
- `wapi_sms4_algo.o`: `Sbox` and `CK` are whole; `FK` is unlinked (the C writes the FK constants
  inline);
- `wapi.o`: `gWapiSm` is whole (its C is `rate_helpers/wapi_w47_data.c`); `libwapi_reversion_git`
  is unlinked.

`targets/esp32c3/gen/data-manifest.json` gains the two generated files. `c3_data_members(libwapi.a)`
now runs in every removal build, and `tools/archive-out/archives.json` marks libwapi `out`.

## Grades: 10 partial -> strong (2026-12-18)

The domain of each body was taken from its real retail call sites (the g_ic+0x274 callback slots
and sm->ops; `infeasible-review/PROOFS.md` lists every site). Generic wave47 cases outside those
domains are labelled `beyond_domain`: they run and compare, but their branch outcomes do not count.
New hand cases cover the in-domain arms.

- `wapi_set_key` is strong with no proof needed. `wapi_txcb` installs the group key with the
  broadcast address, and message 3/3 installs the pairwise key with the BSSID, so both arms run
  in domain.
- 9 bodies are strong because their remaining one-way-in-domain sites were reviewed infeasible
  (infeasible-review-03, 17 sites; `tools/infeasible_sites.json`): `wapi_get_bssid`,
  `wapi_set_bssid`, `wapi_parse_wapi_ie`, `wapi_set_assoc_wapi_ie`, `wapi_mk_mic`,
  `wapi_sm_set_assoc_wapi_ie_default`, `wapi_derive_base_key`, `wapi_sm_set_param` and
  `wapi_sm_set_ap_wapi_ie`.
- `wapi_sm_wpi_crypt.part.0` became strong later the same day. The review rejected 0x42 as a
  proof; length-16 cases now run it both ways. 0x48, the byte-tail loop, is infeasible: the
  reviewer identified it independently (REVIEW.md L190), and the coordinator approved it
  (`infeasible-review/PROOF-0x48.md`).
- Still partial:
  - `wapi_sm_rx_pkt`: 0x12, the deinit window.
  - `wapi_supplicant_key_neg_complete`: whether its cipher arms are in domain is not settled.
  - The no-c3-caller bodies `wapi_sm_get_param` and `wapi_sm_wpi_calc_mic`.

libwapi grades: 38 `strong`, 4 `partial`; 130/158 sites reached both ways by in-domain cases.
