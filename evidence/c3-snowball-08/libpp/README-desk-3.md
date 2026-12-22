<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libpp desk 3: pp.o, pm.o and pm_beacon_offset.o (2026-12-21, desk only)

**Scope.** These are the 77 libpp.a entries in `ledger/esp32c3.json` with coverage other than `whole`, in members
`pp.o`, `pm.o` and `pm_beacon_offset.o` (archive sha256 `cc2a0cf5…6b8c4b16333`). 38 of them already have a
disposition in `libpp/dispositions.json` and are listed unchanged. This desk proposes a status for the other 39.
Everything is a proposal, and the coordinator decides. No board was used and the ledger is unchanged.

Per-body text, with its callers, is in `desk-3.json`.

| Status | Count | Bodies |
|---|---:|---|
| existing | 38 | unchanged (`dispositions.json`) |
| no-c3-caller | 15 | 6 `empty_func_*` slot fillers, `pm_beacon_offset_set_rx_beacon_standard`, `pm_tbtt_quick_wake_configure`, `ppRegisterTxDoneUserActionCallback`, `esp_wifi_enable_easy_fragment`, `rotr`, `ppGetTxQFirstAvail_Locked`, `pm_beacon_misc_process`, `pm_pend_noise_check`, `pm_noise_check_process` |
| disabled-by-esp-idf | 11 | 7 real `pm_beacon_offset_*` bodies, `pm_update_tsf_tick_interval`, `pm_update_modem_sleep_default_params`, `wifi_pm_sleep_lock_acquire`/`_release` |
| board | 6 | `pm_coex_go_to_sleep`, `pm_is_dream`, `pm_on_probe_resp_rx`, `is_off_channel`, `pm_enable_send_wake_null_on_channel`, `ppSetBarRate` |
| rig-gap | 2 | `pm_on_tsf_timer`, `pm_illegal_beacon_logger` (ruled; carried into `dispositions.json`) |
| rom-equiv-debt | 1 | `pm_enable_sleep_delay_timer` (ruled: stays ROM-equivalence debt) |
| held | 4 | `ppCalTkipMic`, `pp_gettid`, `ppResortTxAMPDU`, `pp_default_event_handler` |

## pm_beacon_offset.o: the Kconfig gate

`ptr_beacon_offset_funcs` is a 17-slot table. Two functions fill it:
- libpp's weak `pm_beacon_offset_funcs_init` installs the real bodies;
- `pm_beacon_offset_funcs_empty_init` installs the `empty_func_*` stubs.

ESP-IDF chooses between them at build time. `esp_wifi/src/wifi_init.c:791-797` is compiled under
`#ifndef CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE`. It defines a strong `pm_beacon_offset_funcs_init` that only
calls the empty init.

The Kconfig gate:
- `ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE` (`esp_wifi/Kconfig:533`) is a bool, default n. It depends on
  `ESP_WIFI_SLP_BEACON_LOST_OPT && !ESP_WIFI_ENHANCED_LIGHT_SLEEP`.
- `ESP_WIFI_SLP_BEACON_LOST_OPT` (`Kconfig:468`) is a bool with no default, so it is n.
- The beacon-lost timeout, threshold and policy options only tune `BEACON_LOST_OPT`. None of them installs the
  real table.

So in the default image every real body is absent. The reach round classified them
`unlinked_referenced_in_archives`.

Slot readers come from every load of the table pointer in the pinned archives. Only libpp references the table:
- `pm.o` reads offsets 0, 4, 8, 12, 16, 36, 40, 44, 48 and 52;
- `if_hwctrl.o` reads 20 and 28;
- `pp_timer.o` reads 24.

Nothing reads 32, 56, 60 or 64.

Dispositions that follow:
- **Disabled-by-esp-idf (the code is absent from the image):** configure, get_average, get_expect, get_params,
  get_rx_beacon_success_rate, resample_timeout and resample_timeout_process. Each is reachable under the opt-in.
  The pp-features app (snowball 07) already reached this member's whole entries that way.
- **`pm_beacon_offset_set_rx_beacon_standard`: no-c3-caller in every configuration.** Its slot's only reader,
  `ic_beacon_offset_set_rx_beacon_standard`, has a no-c3-caller root in libnet80211.
- **The six open `empty_func_*` stubs: no-c3-caller.**
  - Slots 32, 56 and 60 have no reader.
  - Slot 28's reader has the dead root above.
  - Slot 20 is read only through `esp_wifi_beacon_offset_configure`, which ESP-IDF calls only when the opt-in is
    on, and then the real body fills slot 20.
  - Slot 24 is read only by `pp_timer_resample` for timer id 12. Only `pm_beacon_offset_resample_timeout` posts
    that id, and it exists only under the opt-in.

  So no configuration both installs one of these stubs and calls its slot.

## ROM-side arguments

ppTask is bound to ROM. Four ROM functions read `pp_wdev_funcs` slots of bodies in this scope:
`pm_on_beacon_rx` (+644), `pm_tbtt_process` (+584), `ppRxFragmentProc` (+160) and `pm_rx_data_process` (+684).
`esp32c3.rom.ld` and `esp32c3.rom.eco7.ld` comment out the bindings of `pm_on_beacon_rx`, `pm_tbtt_process` and
`ppRxFragmentProc`; `pm_rx_data_process` is bound in eco7 only.

In all three ROM revisions, nothing in ROM calls these ROM bodies or their `__call_` stubs, and no ROM data word
holds either address. The controls `memcpy` (363–374 callers) and `ets_printf` are found. So these bodies run only
if flash code links to the stub.

That gives:
- **`pm_beacon_misc_process` (+644) and `pm_pend_noise_check` (+584): no-c3-caller.** This follows the dead-ROM-reader
  precedent of lmacReachLongLimit.
- **`ppGetTxQFirstAvail_Locked`: no-c3-caller.** It is bound to ROM, and nothing in flash or ROM refers to the libpp
  body, the ROM body or the stub. It has the same shape as `wDev_IndicateAmpdu`, and it is also open ROM-equivalence
  debt.

**ppTask signals.** The jump tables were decoded from the flash ppTask relocations and from the ROM tables
(rev0 `0x3ff1b594`, rev3 `0x3ff1b5a8`, rev101 `0x3ff1b84c`).
- Signal 27 goes to `pm_on_tsf_timer` on flash and on rev101; rev0 and rev3 ppTask never read +740.
- Signal 8 (`pp_timer_do_process`) carries the timer id that `pp_timer_process` was given. Its 12 call sites pass
  the constants 2–13. Timer ids 0 (`pp_timer_noise_check` → `pm_noise_check_process`) and 1 (`pp_timer_tbtt`) are
  never posted.

## Board proposals (route and callers; details in desk-3.json)

- **`pm_coex_go_to_sleep`:** rerun `apps/coex-station` with the C body linked. Its callers
  `pp_timer_coex_slice` → `pm_coex_slice_timeout_process` (a tail call) are whole from
  `libpp-coex-cov-wpa2-20261218T111025`. That round's coverage names `pm_coex_go_to_sleep` as a caller, so the body
  ran, but its C was not counted.
- **`pm_is_dream`:** rerun mesh scenario g (`meshg-gnorm`) with the coverage shard that holds it. Its caller is
  `esp_mesh_pm_tbtt_timeout_process` after `ppCheckTxQIdle` returns nonzero.
- **`is_off_channel` and `pm_enable_send_wake_null_on_channel`:** the board connects as a station in APSTA mode.
  - `ieee80211_sta_new_state` arms a 300 ms wake-null timer when the mode is neither STA nor AP. That timer leads to
    `send_wake_null_timeout_process`, which calls `is_off_channel`.
  - Starting a scan at the CONNECTED event should make the timer fire off-channel, which reaches
    `pm_enable_send_wake_null_on_channel`. That body needs JTAG.
  - `esp_wifi_set_band_mode` is a second caller of `is_off_channel`.
- **`ppSetBarRate`:** toggle `esp_wifi_config_11b_rate` (a public API) with libpp coverage. The call goes through
  `ic_set_bar_rate`. Cleared to run (coordinator, "2026-12-21 rulings: libpp desk-3 questions").
- **`pm_on_probe_resp_rx`:** suppress beacons long enough for the beacon-loss AP probe, while the AP keeps
  answering probe requests. First check whether hostapd `STOP_AP` still answers them; if it does not, this becomes
  a rig-gap. Ruled acceptable only if hostapd answers probes while not beaconing (coordinator, "2026-12-21 rulings: libpp desk-3 questions").

**Ruled rig-gap (coordinator, "2026-12-21 rulings: libpp desk-3 questions"):** `pm_illegal_beacon_logger` needs a beacon from the associated BSSID with beacon
interval 0 or no TIM. Our AP cannot send one, and crafted frames are not used.

## Rulings (coordinator, "2026-12-21 rulings: libpp desk-3 questions")

- **`pm_on_tsf_timer`:** its only trigger is signal 27 from `wdev_process_tsf_timer`. The flash `wDev_ProcessFiq`
  posts it when the PWR interrupt status has a bit in 0x1e0.
  - No code sets those enable bits. A store census of the enable register over flash and all three ROMs finds only
    two writers, both no-c3-caller.
  - The register is undocumented, so under the 12-18 ruling its read is unconstrained.
  - Ruled **rig-gap**: a hardware status the rig cannot induce.
- **`pm_enable_sleep_delay_timer`:** it is in `rom_override.ROM_ONLY` (triage-02 hazard 2), so its C runs in no
  image. Ruled: it stays ROM-equivalence debt, and no board proposal is possible.

## Held

- **`ppCalTkipMic` and `pp_gettid`:** held (private); see coordinator. Their caller is `ppRxFragmentProc`, the
  same held caller as for `ppAssembleMicHdr`.
- **`ppResortTxAMPDU`:** held; see coordinator. It is also ROM_ONLY and in group c.
- **`pp_default_event_handler`:** see coordinator.

## Reproduce

Run from the repository root with `IDF_PATH` set and the riscv32-esp-elf toolchain on PATH. The ROM ELFs come
from `esp-rom-elfs` 20260528.

```sh
D=evidence/c3-snowball-08/libpp
N="is_off_channel pm_beacon_misc_process pm_coex_go_to_sleep pm_enable_send_wake_null_on_channel
pm_enable_sleep_delay_timer pm_illegal_beacon_logger pm_is_dream pm_noise_check_process pm_on_probe_resp_rx
pm_on_tsf_timer pm_pend_noise_check pm_tbtt_quick_wake_configure pm_update_modem_sleep_default_params
pm_update_tsf_tick_interval wifi_pm_sleep_lock_acquire wifi_pm_sleep_lock_release empty_func_p_pconfg_r_void
empty_func_p_pvoid_r_void empty_func_p_u8_r_void empty_func_p_u8_u8_float_float_pparams_r_void
empty_func_p_u8_u8_pu16_pfloat_r_void empty_func_p_void_r_float pm_beacon_offset_configure
pm_beacon_offset_get_average pm_beacon_offset_get_expect pm_beacon_offset_get_params
pm_beacon_offset_get_rx_beacon_success_rate pm_beacon_offset_resample_timeout
pm_beacon_offset_resample_timeout_process pm_beacon_offset_set_rx_beacon_standard
esp_wifi_enable_easy_fragment ppCalTkipMic ppGetTxQFirstAvail_Locked ppRegisterTxDoneUserActionCallback
ppResortTxAMPDU ppSetBarRate pp_default_event_handler pp_gettid rotr pp_timer_resample pp_timer_noise_check
wdev_process_tsf_timer pm_on_beacon_rx pm_tbtt_process ppRxFragmentProc pm_rx_data_process
pm_tx_data_done_process pm_beacon_offset_funcs_init pm_beacon_offset_funcs_empty_init
ic_beacon_offset_configure ic_beacon_offset_set_rx_beacon_standard ic_set_bar_rate ic_register_pp_tx_done_cb
ic_update_tsf_tick_interval ic_update_modem_sleep_default_params ppTask pp_timer_process
ieee80211_timer_process"
python3 $D/refscan.py      $D/desk-3/refscan.json      $N
python3 $D/romidf_check.py $D/desk-3/romidf.json       $N
python3 $D/desk-3/romcallers.py $D/desk-3/romcallers.json pm_on_beacon_rx pm_tbtt_process ppRxFragmentProc \
    pm_rx_data_process pm_tx_data_done_process ppGetTxQFirstAvail_Locked ppResortTxAMPDU \
    pm_enable_sleep_delay_timer ppTask memcpy ets_printf
python3 $D/desk-3/romslots.py   $D/desk-3/romslots.json  160 200 356 428 584 644 684 716 740 4
python3 $D/desk-3/wdevslots.py  $D/desk-3/wdevslots.json ppCalTkipMic ppResortTxAMPDU pp_timer_do_process \
    pm_on_beacon_rx pm_pend_noise_check pm_beacon_misc_process pm_enable_sleep_delay_timer \
    pp_default_event_handler pm_on_tsf_timer pp_post ppTxPkt ppProcessTxQ lmacTxFrame ppReSendBar ppMapWaitTxq
```

The `wdevslots.py` controls (`pp_post` +4, `ppTxPkt` +172, `ppProcessTxQ` +176, `lmacTxFrame` +128, `ppReSendBar`
+284, `ppMapWaitTxq` +708) match the review-23 slot map. The `romslots.py` load counts (333, 326 and 319) match
romslots2.py.

The arguments below are read from whole-function disassembly. Regenerate it with
`riscv32-esp-elf-objdump -dr --disassemble=NAME` on the member extracted from the pinned `libpp.a`:
- the `pm_beacon_offset_funcs_init` and `_empty_init` slot stores;
- `pp_timer.o` `g_pp_timer_info` (`objdump -r -s -j .data.g_pp_timer_info`);
- the `ppTask` jump table (`.rela.rodata` of `pp.o`);
- `pm_parse_beacon` (`.wifislprxiram.12`);
- `ieee80211_sta_new_state` at +0xdea.

No listing is committed.
