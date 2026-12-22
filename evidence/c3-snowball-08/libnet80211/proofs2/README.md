<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211: proofs for the six log-hook proof candidates (n80-proofs2, 2026-12-21)

The log-hook work (log-reentry/README.md on claude/n80-loghook, 91027c3a) left six one-way sites
with no hook-reaching `wifi_log` in their windows:

- `wifi_connect_process` 0xf6, 0xfc, 0x104 and 0x274;
- `sta_rx_eapol` 0x1e2 and 0x1e8.

The Kconfig boundary for all six is the default `CONFIG_LOG_MAXIMUM_LEVEL`. This directory takes
the obligations those notes listed:

- the OS-adapter timer slots inside the rmac-timer helper;
- the writers of the stored SSID length, for 0x274;
- other tasks' writes to `g_ic`+509, for `sta_rx_eapol`.

Nothing here changes the ledger or `tools/infeasible_sites.json`.

| Site | Field re-read | Outcome |
|---|---|---|
| `wifi_connect_process` 0xf6 | `g_wifi_menuconfig`+97 | **Proof for review**: [PROOF-wcp-menuconfig97.md](PROOF-wcp-menuconfig97.md). One item needs acceptance or a ruling: **[P-abort]** (the failed-allocation hook inside the timer slot is followed by `ESP_ERROR_CHECK` → `abort()`). The proof also covers a ppTask that outlives an aborted `pp_delete_task` wait (Corollary P1), with no new UB window |
| `wifi_connect_process` 0xfc | `g_ic`+116 | **Conditional proof**: [PROOF-wcp-gic116.md](PROOF-wcp-gic116.md). Every direct, indexed and bulk writer is settled (by address bound or by running only on ppTask). Premise E, the 30-group escape residue of the `g_ic` census, is open |
| `wifi_connect_process` 0x104 | stored STA SSID length (`s_wifi_nvs`+4) | **Analysis debt.** The window holds no call that can run application code (only `wifi_nvs_get`), so the question is other tasks. The writer census of this field includes stores through the NVS item table, whose destination pointers `wifi_nvs_cfg_item_init` keeps in heap memory (ESC_MEM). Closing it needs a heap points-to lemma, which this brief skips. Some census rows for this field are also withheld (private) |
| `wifi_connect_process` 0x274 | stored STA SSID length | **Held (private); see coordinator.** The window contains the hook-reaching WARNING at 0x21c, so nested public-API calls on ppTask are in scope. The value bound of the field under those calls depends on writers in the area of a private lead |
| `sta_rx_eapol` 0x1e2 | `g_ic`+509 | **Held; see coordinator** (the no-other-task-writer line was stopped) |
| `sta_rx_eapol` 0x1e8 | (only after 0x1e2's other arm) | **Held; see coordinator**, with 0x1e2 |

## What the timer-slot obligation found

`wifi_check_and_handle_rmac_timer_pending` reaches OS-adapter slots 224/228/232/236
(`_timer_arm`, `_timer_disarm`, `_timer_done`, `_timer_setfn`; on the C3 the two ESP32-only
`dport` slots are absent, so these are 8 bytes below the header's ESP32 layout).

- On the default adapter these go to `ets_timer_*` in `esp_timer/src/ets_timer_legacy.c`, through
  `esp_coex_common_timer_*_wrapper` for 228/232/236.
- Their closures (`esp_timer_stop`, `_delete`, `_start_once`, `_create`) run no application code,
  with one exception: `esp_timer_create`'s `heap_caps_calloc` failing.
- That calls the application's failed-allocation hook inline. `ets_timer_setfn`'s `ESP_ERROR_CHECK`
  then aborts. That is **[P-abort]** in PROOF-wcp-menuconfig97.md §4.

So the windows of 0xf6, 0xfc and 0x104 run no application code that can return into them.

## Tools and outputs

- [cg.py](cg.py): a direct-call graph over the 17 pinned archives' relocations, with ancestors,
  roots and root classes (IPC handler, ieee80211 timer, `net80211_funcs` slot, other
  address-takers). Outputs: [roots-menuconfig.txt](roots-menuconfig.txt),
  [roots-gic116.txt](roots-gic116.txt).
- [mcuse.py](mcuse.py): the uses of `g_wifi_menuconfig` in the other archives. Output and triage:
  [other-archives-menuconfig.txt](other-archives-menuconfig.txt).
- [romscan.py](romscan.py): the ROM users of `g_wifi_menuconfig_ptr`, in rev0, rev3 and rev101.
  Output and triage: [rom-menuconfig.txt](rom-menuconfig.txt).
- `globflow.py` and `report.py` (in `../globals/`): [census-p2.txt](census-p2.txt) (libnet80211 +
  ROM ld names) and [controls-p2.txt](controls-p2.txt).
  - The tool's controls reproduce: mesh anchor positive 2 / negative 0; the interprocedural
    `s_wifi_nvs`+4 store is found, and lost without anchors.
  - The target controls show the same: `g_wifi_menuconfig:97-97` drops from 3 rows to 0 without
    anchors, and `g_ic:116-119` loses `ieee80211_ifattach` 0x88.

## All-archive runs

The same `globflow.py` targets were also started over all 17 archives, with and without the
rev0/rev3/rev101 ROM bodies. Their status at handover is recorded at the end of this section.
The 0xf6 proof cites the libnet80211-only census plus `mcuse.py` with its triage
(PROOF-wcp-menuconfig97.md §2).

Status at commit: the four all-archive runs (`g_wifi_menuconfig:97-97` alone, and the combined
targets) had not finished.

## Reproduce

Listings as in `../globals/README.md` ("Commands"): `lst/` holds `objdump -dr --no-show-raw-insn`
of each pinned archive (and `readelf -rW` as `*.rel` for `cg.py`), plus `objdump -d` of the three
ROM ELFs. Per-proof commands are in each PROOF file.
