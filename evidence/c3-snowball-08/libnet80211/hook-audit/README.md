<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211 fixture-hook audit (2026-12-20)

**Question.** Which cases let a stub or hook change caller-visible state that the body then reads
again? The body reads a location (or writes it), calls a stubbed callee, and reads the same
location afterwards. In between, a Python observer (`*_callbacks.py`, verify.py's scan-lock
hooks) or a stub's own code changes the location. Each such window is classed:

- **(a)** a retail writer can make that change in that window. The writer and task context are
  cited, and the case stays.
- **(b)** no such writer is shown. The case is labelled beyond-domain, and branch coverage is
  lowered honestly.
- **held**: the window is in an embargo-adjacent or private-lead body.

The audit started from `../strength-out/MGMT-OUTPUT-AUDIT.md`.

## Method

`tools/hook_audit.py` runs oracle/rv32/verify.py's retail preflight in-process; verify.py itself is
unchanged. The tool wraps only Unicorn and the leaf-campaign `Machine`. For every tracked,
unmutated retail run it records four kinds of event:

- body loads and stores (pc inside the graded body);
- Python `mem_write`s made while the emulator runs, attributed to the issuing callback file, line
  and callee;
- guest stores whose pc lies outside the body, attributed to the image symbol or stub that holds
  the pc;
- for each foreign write, which argument register (a0..a7) the address is relative to.

A hit is a byte that:

1. the body read or wrote,
2. a foreign write then changed, and
3. the body then read again before storing to it itself.

`hits.json` lists every hit group: body, writer, the two body pc offsets, case indices, and the
class with its citation. The list is complete, so it includes windows where coverage does not change.

- **Scope.** 1,208 libnet80211 ledger bodies are graded by rv32-capacity. All their cases were
  audited, including those already labelled beyond-domain. The other 14 bodies are as follows:
  - 3 leaf-campaign bodies: `tools/leaf-campaign/verify.py` makes no memory writes while
    emulating, only setup writes before `emu_start`.
  - 11 bodies are board-only.
- **Positive control.** The audit finds the known `ieee80211_mgmt_output` timer-arm stores
  (0x1d2→0x240, 0x11e→0x248). It also finds stub-asm (guest) writers, for example
  `ieee80211_parse_wapi`'s parse-callback stub.
- **Run.** Each run takes about 40 s for all bodies with 12 processes.

    . $IDF_PATH/export.sh
    uv run --script tools/hook_audit.py NAME... --out DIR

## Results: 73 hit groups in 41 bodies

| Body | Writer (callee) | Class | Body pc read → re-read |
|---|---|---|---|
| `addba_response_txcb` | `addba_get_rap_from_private` | a | 0x3e→0x100 |
| `cnx_do_handoff` | `wpa_cb_16` | b | 0xd2→0x192 |
| `cnx_node_join` | `wpa_cb_52` | a | 0x14→0x276, 0x18→0x272 |
| `cnx_obss_scan_done_cb` | `ieee80211_getmgtframe` | a | 0x1c→0xc8 |
| `cnx_update_bss_more` | `memcpy` | a | 0xc2→0x144 |
| `esp_mesh_get_active_duty_cycle` | `ieee80211_ioctl` | a | 0x26→0x6c, 0x26→0x74 |
| `esp_mesh_get_network_duty_cycle` | `ieee80211_ioctl` | a | 0x36→0x7e, 0x36→0x8c, 0x36→0x9a, 0x38→0x8a, 0x40→0xa2 |
| `esp_mesh_get_running_active_duty_cycle` | `ieee80211_ioctl` | a | 0x10→0x48 |
| `esp_mesh_is_roots_found` | `ieee80211_ioctl` | a | 0x10→0x44 |
| `esp_wifi_get_tsf_time` | `wifi_get_tsf_time_process` | a | 0x16→0x4a, 0x4→0x48 |
| `esp_wifi_get_tsf_time` | `ieee80211_ioctl` | a | 0x16→0x4a, 0x4→0x48 |
| `esp_wifi_op_class_supported_internal` | `esp_wifi_get_band_mode` | a | 0x2a→0x6c |
| `esp_wifi_scan_sort_ap_records` | `memmove` | a | 0x100→0x108 |
| `esp_wifi_set_country_code` | `ieee80211_regdomain_get_country_info` | a | 0xe→0x4c |
| `ftm_initiator_start_session` | `chm_set_snd_chan` | a | 0x40→0x72 |
| `ftm_send_initial_resp` | `ftm_create_responder_session` | a | 0x22→0x64 |
| `ftm_start_initiator_local` | `chm_set_snd_chan` | a | 0x2f4→0x31a |
| `hostap_recv_mgmt` | `esp_wifi_get_event_mask` | a | 0x4f4→0x4fe |
| `ieee80211_alloc_proberesp` | `wpa_cb_1` | a | 0x1e→0xec |
| `ieee80211_ampdu_age_all` | `ieee80211_ampdu_age_bss` | a | 0x2e→0x64, 0x64→0x64 |
| `ieee80211_ampdu_reorder` | `ampdu_dispatch_upto` | a | 0x144→0x144 |
| `ieee80211_auth_construct` | `wpa_cb_2` | a | 0x2e→0x8c |
| `ieee80211_beacon_alloc` | `wpa_cb_1` | a | 0x1c→0xb6 |
| `ieee80211_beacon_construct` | `wpa_cb_1` | a | 0x1b0→0x1bc |
| `ieee80211_encap_esfbuf` | `ieee80211_align_eb` | a | 0x10c→0x1a0, 0x92→0x1a0 |
| `ieee80211_encap_esfbuf` | `ieee80211_crypto_encap` | a | 0x15a→0x18a |
| `ieee80211_mgmt_output` | `osi_timer_arm_cb` | b | 0x11e→0x248, 0x1d2→0x240, 0x1d6→0x1de, 0x208→0x1e8 |
| `ieee80211_parse_beacon` | `poke_cb` | held | 0x15a→0x572, 0x418→0x174, 0x56→0x214, 0xcc→0x5f0 |
| `ieee80211_parse_wapi` | `wapi_parse_cb` | b | 0x30→0x4a |
| `ieee80211_public_action_send_mesh_awake` | `ieee80211_getmgtframe` | a | 0x6c→0x80 |
| `ieee80211_send_action_vendor_spec` | `ieee80211_construct_action_vendor_spec` | a | 0x8→0x14 |
| `ieee80211_set_tx_pti` | `osi_pti_cb` | b | 0x14→0x22 |
| `offchan_txop_start` | `ieee80211_construct_action_vendor_spec` | a | 0x1e→0xb2 |
| `public_send_action_ftm_req` | `ieee80211_getmgtframe` | a | 0x2c→0x8e |
| `scan_add_ssid` | `scan_parse_owe_opclass_chan` | a | 0x84→0x122, 0x88→0x126 |
| `scan_add_ssid_do` | `wapi_parse_ie` | a | 0x120→0x1d2, 0x122→0x1d8 |
| `scan_get_scan_id` | `fixture_unlock` | a | 0x2c→0x42 |
| `scan_parse_beacon` | `scan_parse_owe_opclass_chan` | a | 0x268→0x2a8 |
| `scan_profile_check` | `scan_parse_owe_opclass_chan` | a | 0xf6→0x104 |
| `scan_profile_check` | `ieee80211_parse_rsn` | a | 0x1b8→0x3ca, 0x1b8→0x696, 0x1b8→0x71e, 0x1b8→0x75c |
| `scan_profile_check` | `wpa_wep_cb` | a | 0x580→0x5ca |
| `scan_set_scan_id` | `fixture_unlock` | a | 0x2e→0x48 |
| `wifi_get_tsf_time_process` | `esp_wifi_get_mode` | a | 0x18→0x26 |
| `wifi_nvs_compare_cfg_diff` | `osi_nvs_get_u8` | a | 0x2e→0x6e |
| `wifi_nvs_compare_cfg_diff` | `osi_nvs_get_i8` | a | 0x32→0xc8 |
| `wifi_nvs_compare_cfg_diff` | `osi_nvs_get_u16` | a | 0x2a→0x112 |
| `wifi_set_country` | `ieee80211_regdomain_get_country_info` | a | 0x10→0x150, 0xe→0x5a |
| `wifi_set_country` | `memcpy` | a | 0xd8→0x116 |

### (a): out-parameters (61 groups)

Almost every hit is a callee filling an out-argument that the body initialised or read first: a
stack variable or a field the caller passes. The retail callee writes that location during the call,
on the caller's task. `hits.json` cites each writer, for example:
- `ampdu_dispatch_upto` +0x90;
- `ieee80211_ampdu_age_bss.isra.0` +0x1e/+0x8c;
- `chm_set_snd_chan` +0x22;
- `ccmp_encap` +0x18/+0x20;
- `scan_parse_owe_opclass_chan` +0x44/+0x48;
- ESP-IDF's `wpa_ap_get_wpa_ie`, `wpa3_build_sae_msg`, `wpa_ap_get_peer_spp_msg` and the NVS getters.

The body's own memcpy/memmove calls (`cnx_update_bss_more`, `wifi_set_country`,
`esp_wifi_scan_sort_ap_records`) also count as (a).

`scan_get_scan_id` / `scan_set_scan_id` (verify.py's `fixture_unlock`) are (a) by concurrency.
- After the `g_wifi_global_lock` release, these can store `g_scan`+276:
  - `scan_set_scan_id`, reached through `esp_wifi_scan_start` on a second, higher-priority app
    task (12-20 priority ruling);
  - `scan_done` on the Wi-Fi task.
- Neither body has a conditional branch, so the window only affects the logged value.

**Not judged here.** Whether the *value* a hook writes is one the retail callee would write on that
case's state is the 12-19 synthetic-output ruling. This audit does not settle it. Values worth a
check:
- `ieee80211_ampdu_age_bss`: the hook copies the first word of its argument, where retail writes
  0x927c0 or a computed minimum;
- `ftm_create_responder_session`: FTM is off in the default sdkconfig.

### (b): labelled beyond-domain (this branch, plus 680381c2)

| Body | Window | Why (b) | Branch coverage | Ledger |
|---|---|---|---|---|
| `ieee80211_mgmt_output` (680381c2) | timer-arm stores addr1 / vap+236 / txdesc+20 / vap+312 | OS-adapter timer arm/disarm run no app code; no writer shown | 21/23 → 19/23 (0x246, 0x24e) | partial → partial |
| `ieee80211_parse_wapi` | parse-callback stub clears g_ic+628 (+0x30 → +0x4a) | writers `ieee80211_register/unregister_wapi_cb` not shown in the callback window | 8/8 → 7/8 (0x4e) | **strong → partial** |
| `cnx_do_handoff` | `wpa_cb_16` (`wpa_sta_disconnected_cb`) stores vap+320 (+0xd2 → +0x192) | ESP-IDF's callback writes supplicant state only; no vap+320 writer shown | 17/19 → 15/19 (0x196, 0x320) | partial → partial |
| `ieee80211_set_tx_pti` | `osi_pti_cb` writes \*pti (+0x14 → +0x22) | `coex_pti_get_wrapper` returns without writing \*pti when coexistence is off (default sdkconfig) | none (branch-free) | strong, unchanged |

- **parse_wapi.** Case 8 and its three fuzz variants (`fuzz_cases/ieee80211_parse_wapi.json`,
  base 8) are labelled.
- **set_tx_pti.** The three old cases are labelled. Three in-domain cases replace them: tag
  `PTI_NO_WRITE` at arena+0x3fb4 (free, next to the A-MSDU tag), where the hook writes nothing
  and pti stays 0.
- **cnx_do_handoff lead.** A possible way to re-admit these cases, not followed:
  `wps_sm_notify_deauth`, which runs from `wpa_sta_disconnected_cb` while WPS is active
  (`esp_wifi_wps_enable`), calls `wps_finish`/`wps_handle_failure`. Those might reach a
  connect-state writer synchronously.

### Held

`ieee80211_parse_beacon` (`poke_cb`, 4 windows): held (private); see coordinator.

## Ledger effect (lowering exceptions needed)

| Key | Before | After |
|---|---|---|
| `ieee80211_parse_wapi` | 8/8, strong | 7/8, partial |
| `cnx_do_handoff` | 17/19, partial | 15/19, partial |
| `ieee80211_mgmt_output` (680381c2) | 21/23 | 19/23 |

README C3 table: libnet80211 strong 1,121, partial 99, both ways 6,772 / 6,969.

## Notes for the coordinator

- **`ieee80211_parse_wapi`.** Every arm past +0x38 needs a registered WAPI ops table (g_ic+628).
  The only writers are `ieee80211_register_wapi_cb` and `ieee80211_unregister_wapi_cb`, already
  disposed as disabled-by-esp-idf (CONFIG_ESP_WIFI_WAPI_PSK). The body's in-domain arms may
  therefore be fewer still. I did not act on this.
- **Stale verify.py exemption comments** (not edited; for your hash-changing batch):
  - `oracle/rv32/verify.py:6337-6339`: `ieee80211_mgmt_output` 0x246/0x24e "infeasible" re-read
    notes. Both sites are now one-way and listed only under `beyond_domain_sites`.
  - `:6454-6458`: `cnx_do_handoff` 0x196 "infeasible: re-read of sta vap+320 … only logging,
    event and coex-policy callees run in between" and 0x320 "same byte is 3 here, never 2".
    No reviewed proof backs either, and both are now one-way via the labelled cases. The comment
    also leaves out `wpa_sta_disconnected_cb` from the callees in the window.
  - `:6462-6464`: `cnx_auth_done` 0x82 is exempt on "memcmp at 0x6c already dereferenced the first
    result (+72), so NULL needs the two calls to disagree". That is a faults-first basis, with no
    reviewed proof.
