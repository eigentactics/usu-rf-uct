<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Per-arm domain notes: the four bodies the review-51 proofs complete

Rule (coordinator, 2026-12-18): every counted arm must be reached by at least one in-domain case.
Otherwise it needs an approved proof, or the body stays partial.

Fixture: `oracle/rv32/case_families/wave30.py`.

Arms per case come from `tools/regress.py --case-edges`. The command and the analysis that lists
"arms reached only by out-of-domain cases" are in the README. Message fields are judged by what the
public wrapper writes into the ioctl message; dispatch is covered by the signal-6 census in
PROOF-scan-msg-arg.md. Callee returns follow the callee-return ruling. Stored state follows the
ruling on stored values: name an in-domain writer.

## wifi_scan_start_process (16 sites; 0x8a reviewed infeasible, review 51)

All counted arms are reached by in-domain cases.

**Message fields** (esp_wifi_scan_start, esp_wifi_promiscuous_scan_start):
- +8 is 0, or 1 for the default-config scan (`f6` and `180`/`182` in the scan wrapper). This decides
  arms 0x5c and 0x86.
- +12 is 0, or the promiscuous callback argument. This decides 0x176.
- +32 is the application's scan_type, any value. This decides 0xb4: s3 = (scan_type == 0).

**Stored state:**
- **Mode, nvs[0]** (0x2a): 1 and 3 versus 2, set with esp_wifi_set_mode.
- **ic+16, the STA interface** (0x72). It can be NULL at dispatch. Scenario: one application task
  calls esp_wifi_scan_start (the wrapper requires "started"), then another task's esp_wifi_stop
  message is dispatched first. wifi_destroy_sta clears ic+16 (`4c: sw zero,16(s0)`). This is
  in-domain concurrency.
- **STA state +152 and +320** (0x78): connected or idle states.
- **g_wifi_menuconfig+97** (0xc0): copied by wifi_init_process from `wifi_init_config_t` byte 149
  (`134`..`13a`, `168`..`174`). Any value is in domain under the hand-written-config ruling.
- **ic+116, the mesh context** (0xc6, 0x19e): set by esp_mesh_start.
- **WPS flag** (0xd6): set by esp_wifi_wps_start.
- **The random-MAC scan flag** (0xf0): set by this body at `12a`. It is still 1 when a second
  esp_wifi_scan_start arrives before the first scan's flag is cleared.

**Callee returns:**
- ieee80211_espnow_get_init_flag (0xe2): set by esp_now_init.
- ieee80211_sta_scan (0x196): 0, or an error such as allocation failure. Both are in domain.

## wifi_set_channel_process (23 sites; 0x94 reviewed infeasible, review 51)

**Message:** primary 6 and secondary 1, from esp_wifi_set_channel. The wrapper requires "started"
(ic+489 > 1) or promiscuous (ic+491).

**Callee returns:**
- wifi_check_chan_param (0x4e): 0 or non-zero. With a country set through esp_wifi_set_country that
  excludes channel 6, or that excludes HT40 above it, the real callee returns 0. The same applies to
  ieee80211_regdomain_check_ap_channel (0x82).

**Stored state:**
- **Mode** (0x74, 0x86, 0x8e, 0x9c, 0xba, 0xc0, 0xe6, 0x158): 0..4. wifi_set_mode_process accepts
  modes up to 4 (`1c`) and stores the mode while Wi-Fi is not started (`ec`). With promiscuous mode
  enabled (wifi_set_promis_process needs no start), set_channel is then accepted.
- **ic+16 NULL in STA or APSTA mode** (0x12a, 0x122): the same promiscuous-before-start scenario, or
  a dispatched stop.
- **ic+20, the AP interface** (0xa4): NULL when the AP is not started.
- **STA state +152 and the scanning flag gScanStruct+70** (the 0xa0/0xc4 inputs): set by connect and
  scan.
- **max_connection** 1, 10 and 11, and station slots present or absent (0xa8, 0xae, 0xb4).
  Stations associate through ordinary SoftAP use. max_connection ≤ 15 (PROOF-sta-list-max-conn.md).
  The second fixture group's slot words are node pointers with chosen low bytes. The arms they
  reach are also reached by first-group cases.

**Out of domain:** case 5 stubs chm_get_band_from_chan to return 2, but the real function returns 1.
Its only exclusive arm, 0x170 taken, is proved infeasible in PROOF-domain-arms.md §2 (pending review).

## wifi_set_protocol_process (15 sites; 0xa0 reviewed infeasible, review 51)

**Message:**
- ifx +8 ∈ {0, 1, 2}: the wrappers reject ifx > 2.
- Protocol code +9 ∈ {1..4}: PROOF-domain-arms.md §1.
- LR flag +10 ∈ {0, 1}.

Cases 2..14 use code 1, ifx 0, 1 or 2, and LR 0 or 1.

**Stored state:**
- **Mode** 1 or 2 (0x40, 0x5c).
- **Stored protocol** nvs+156 / +1018 (1 or 2) and stored LR +1185 / +1341 (0 or 1) (0x74, 0x7c,
  0x9c, 0xa6). These are written by earlier esp_wifi_set_protocol calls.

**Callee returns:** wifi_nvs_compare_cfg_diff (0x8c, 0xb6, 0xf4) returns 0 with RAM storage (`18`)
or when the NVS copy matches, and non-zero when it differs. The NVS copy differs when changes were
made under esp_wifi_set_storage(WIFI_STORAGE_RAM) and the storage was then switched back. Both are
in domain.

**Out of domain:**
- Case 0 (code 0): its exclusive arm is 0x14 taken.
- Case 1 (code 5): its exclusive arm is 0x22 taken.

Both arms are proved infeasible in PROOF-domain-arms.md §1 (pending review).

## wifi_station_set_config_local_2.constprop.0 (39 sites; 0x34 reviewed infeasible, review 51)

**Message:** the application's `wifi_sta_config_t`, copied by esp_wifi_set_config into message +20.
wifi_set_config_process rewrites or rejects only these fields first:
- the RSSI threshold (`118`..`120`);
- listen_interval 0 → 3 (`124`..`12c`);
- threshold authmode: values above 16, and 11 and 12, are rejected (`130`..`14c`); a short password
  with authmode 0 becomes 3 (`15e`..`180`);
- the PMF / SAE flag fixes at +150.

Fixture values for these fields: bssid_set 0 or 1, authmode 3 or 9 (11 and 12 in cases 2 and 3),
feature flags, flags2 bandwidth bits, 32-byte or short SSID and password. All are application
choices.

**Stored state:**
- The saved-AP records (nvs+160 + 140·i): earlier connects store them.
- ic+514, and the random-MAC validity bytes ic+0x2ee: written by connect and by the random-MAC
  cache.
- `g_wifi_menuconfig+64` feature caps (bit 11 at 0x2d8): hand-written-config ruling.

**Callee returns:** wifi_nvs_set failure (cases 4..30, one site each: the 0x2fc chain). This is
in domain: NVS write errors such as a full partition, with FLASH storage.

**Out of domain:** cases 2 and 3 (threshold authmode 11 and 12, which the only caller rejects).
- 0x1ca fall-through is exclusive to them. It is proved infeasible in PROOF-domain-arms.md §3
  (pending review).
- 0x44c→0x44e was exclusive to case 3. It is now also reached by an in-domain case, appended in
  this batch: case 42, authmode 3, same saved SSID.
- The full-credential cases (31, 32) fill the NVS image with 0x5a or 0xa5 to make copy lengths
  visible. No arm is exclusive to them.
