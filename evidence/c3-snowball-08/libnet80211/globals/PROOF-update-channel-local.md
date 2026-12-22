<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_update_channel 0xf4: local inputs (conditional proof, for review)

**Site.** `ieee80211_update_channel` (ieee80211_ht.o) at +0xf4 tests `(u8)(c - 1) > 13`. Here `c` is
the byte at the argument pointer, or, when the argument is NULL, at the STA BSS node's `ni+171`. The
taken arm logs and hangs (`j .` at +0x11e). The ledger records the site one-way (66/67). The claim
under review is that the hang arm is infeasible in domain: every value that can reach the byte is in
1..14.

**Status.** This is a conditional proof. The frame-derived inputs were already shown validated
(csa-chan-verify, summarised below). This file covers the local inputs and the global writer census
of `g_ic+0x1e4`. Two points-to dependencies remain: the heap bytes `vif+322` and `ni+171`, and the
heap country `ni+684`. These belong to the points-to agent. Until they are reviewed, the site stays
analysis debt; it is not proposed for tools/infeasible_sites.json.

Notation: N = `s_wifi_nvs`, the object `g_wifi_nvs` points to (see section 0).

## 0. Facts taken from the globals census (this directory)

All of these are from `globflow.py` over libnet80211.a, with calls that leave the archive listed as
escapes. The results are in [`census-nvs.txt`](census-nvs.txt) and [`census-gic.txt`](census-gic.txt).

- **G1. `g_wifi_nvs == &s_wifi_nvs`.** The word has one store, `net80211_data_ptr_init` +0x1a, which
  stores &s_wifi_nvs. Its initial value is an R_RISCV_32 to s_wifi_nvs+0. This agrees with
  strength-cnx/g_wifi_nvs-writers.txt.
- **G2. N+1480..+1483 (band_mode word).** Writers:
  - the `wifi_nvs_cfg_init` memset of N;
  - the loader byte store, through the table-driven `wifi_nvs_load` path, clamped to [1,1];
  - `wifi_set_band_mode_process` +0x56 and +0x84.

  esp_wifi_set_band_mode posts only band_mode == 1: +0x20..+0x52 reject band_mode-1 > 2 and any
  value with bit 1 set. The word is therefore 0 (before load) or 1.
- **G3. N+1028..+1039 (country).** Writers:
  - `wifi_set_country`'s 12-byte memcpy (+0x10e) and its +0x15a byte store;
  - `wifi_nvs_set(38)`, and the loader blob, which `wifi_nvs_validate_country` checks before any
    reader;
  - the `wifi_nvs_cfg_init` memset.
- **G4. N+1011 (ap.chan).** The writers are listed in section 2.
- **G5. `g_ic+0x1e4`.** Writers:
  - `sta_rx_csa` +0x158, after its own 1..14 check (frame path, csa-chan-verify);
  - `cnx_softap_csa` +0x11a, whose argument is checked in section 1;
  - `wifi_init_process`'s memset of g_ic.

  The census also reports residual INDEXED rows, BULK rows and escape groups for g_ic. They are
  listed but not yet triaged against byte +484 ([`CENSUS-g_ic.md`](CENSUS-g_ic.md)). G5 is therefore
  open until that triage is done.

## 1. The gate: `chm_check_channel_is_valid(ch)` returns nonzero only for 1..14

`chm_check_channel_is_valid` loads the word at N+1480.
- If bit 0 is set, it returns 1 for `(u8)(ch-1) <= 13` (+0x14..+0x20).
- Otherwise, with bit 1 clear, it returns 0 (+0x24..+0x28).
- Only with bit 1 set does it accept the 5 GHz sets (+0x2a..+0x62).

By G2, bit 1 is never set, so a nonzero return means ch is in 1..14.
`chm_get_band_from_chan` and `chm_get_current_band` both return the constant 1.

## 2. Local producers

**(a) esp_wifi_set_channel → wifi_set_channel_process.**
- +0x46 calls `wifi_check_chan_param(primary, second)` and returns 0x102 on zero.
- `wifi_check_chan_param` +0x10 calls `ieee80211_regdomain_check_channel`, which calls
  `chm_check_channel_is_valid` first (+0x8).
- So every later use of the primary is in 1..14:
  - the AP vif store (+0x118, `vif+322`, heap);
  - chm_set_home/current_channel;
  - `cnx_softap_csa` (+0x180), which stores the same value to g_ic+0x1e4 at +0x11a.
- `ieee80211_regdomain_check_ap_channel` also starts with the gate.

**(b) Country, which feeds `ieee80211_regdomain_ap_min_chan`, a channel producer.**
- `ap_min_chan` returns `get_country()[3]` if nonzero, else N+1031.
- `get_country` returns N+1028, except under AUTO with a connected STA BSS: then it returns `ni+684`
  (heap; points-to dependency).
- `wifi_set_country`, the handler of esp_wifi_set_country and esp_wifi_set_country_code:
  - rejects unknown codes (+0x22);
  - requires info.min ≤ schan ≤ info.max (+0x56..+0x66);
  - requires nchan ≠ 0 and schan+nchan ≤ 15 (+0x82..+0x8e).
- The C3 rules come from ESP-IDF's `esp_wifi_regulatory.c`, the non-5G table: C3 has no
  SOC_WIFI_SUPPORT_5G. Every rule there is {1,11}, {1,13}, {1,14} or {14,14}.
- The NVS country blob is loaded raw. That is in domain (12-20 NVS ruling), but
  `wifi_nvs_validate_country` (called from `wifi_nvs_load` +0x148, including the restore path)
  resets it unless schan-1 ≤ 13, nchan-1 ≤ 13 and policy ≤ 1.
- The AP country taken from a frame (`ieee80211_regdomain_update` +0x100..+0x11c, +0xb2/+0xb6) is
  stored only with schan in 1..14.
- Therefore `ap_min_chan()` is in 1..14, given G3 and the `ni+684` lemma.
- The restore window (a zero memcpy at +0x318, then validate at +0x148) runs inside one call on the
  Wi-Fi task. So do all the N+1011 producers below.

**(c) AP channel N+1011.**
- `wifi_nvs_set(26, v)` stores to N+1011. Every `wifi_nvs_set` call in libnet80211 passes a constant
  index.
- The writers are:
  1. The loader: a u8 clamped to [1,14], default 1. The raw byte is stored transiently and replaced
     before `wifi_nvs_load` returns, inside esp_wifi_init. No other task reads it then.
  2. `wifi_nvs_validate_ap_chan` +0x34 writes `ap_min_chan()` when `check_ap_channel` fails.
  3. `wifi_softap_set_config`, reached from esp_wifi_set_config(AP), stores at +0x3c8 and +0x3f4.
     The value is one of:
     - `ap_min_chan()` when the configured channel is 0;
     - the configured channel after `check_ap_channel`, which gates through section 1;
     - the STA's `ni+171` after the same check;
     - otherwise an error return.
  4. `wifi_check_home_channel` +0x6a writes `ap_min_chan()`.
  5. `wifi_softap_start` +0x15e..+0x170 and +0x3f6..+0x408 copy back the AP `vif+322` (heap).
  6. `cnx_csa_fn_process` +0x11a..+0x12c copies g_ic+0x1e4 (G5).

**(d) wifi_softap_start's `vif+322` stores.**
- +0x106 stores N+1011 when the STA is not connected. The alternative at +0x1c2 (N+1336, 5 GHz)
  needs `chm_get_current_band() != 1` at +0xfe, which never holds.
- +0x374 copies the STA `vif+322` (heap).
- `wifi_set_band_process` +0x166 stores a halfword over 322..323. It needs band 2, which
  esp_wifi_set_band rejects while N+1480 == 1 (G2). With band 1 the handler returns at +0x40.

**(e) The STA config channel (N+144) is a scan hint only.** It is compared with `ni+171` and used to
build the scan channel list. No census store from it reaches `vif+322`, `ni+171` or g_ic+0x1e4.

**(f) Other archives.**
- libmesh reaches only the funnels esp_wifi_set_config and esp_wifi_set_country.
- libsmartconfig reaches esp_wifi_set_channel.
- libespnow, libpp, libcore, libwapi and libcoexist have no reference to these producers.

## 3. Frame-derived inputs (summary of ~/scratch/csa-chan-verify/RESULT.md, re-checked here)

- `ni+171` is stored from the RX channel in `scan_parse_beacon` (+0xb7e, +0xcee). That value passed
  `chm_get_chan_info` (1..14) at +0xa8 and must equal the parsed channel (+0x124).
- g_ic+0x1e4 from a CSA element is stored by `sta_rx_csa` +0x158 only after the
  `(u8)(elem[3]-1) > 13` rejection at +0x18..+0x3a.
- The mesh channel switch goes through `sta_rx_csa`.

## 4. Conclusion and dependencies

Every value that can be stored into the byte `ieee80211_update_channel` reads is in 1..14. This
holds given:
- G1..G5 (census, this directory);
- **D1 (points-to):** no store reaches AP/STA `vif+322` other than those listed in csa-chan-verify
  and sections 2(a), (c) and (d);
- **D2 (points-to):** the same for `ni+171`;
- **D3 (points-to):** the same for `ni+684`, the country triplet.

Concurrency: every listed producer runs on the Wi-Fi task. The arguments here are about stored
values, not interleavings. Whether a not-yet-validated value can be observed is limited to the
loader's transient byte inside esp_wifi_init (N+1011), which only Wi-Fi-task code reads.

Not claimed: anything about country *ranges* beyond the 1..14 floor and ceiling of channel producers.
Concerns found along the way that fall outside this site were reported to the coordinator, not here.
