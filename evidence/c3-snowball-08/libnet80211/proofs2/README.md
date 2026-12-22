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
| `wifi_connect_process` 0xf6 | `g_wifi_menuconfig`+97 | **Analysis debt: in-domain race arm.** Review 62 rejected the proof: an aborted `ieee80211_ioctl` wait returns `ESP_OK`, so deinit and re-init can complete while a surviving ppTask is mid-connect, and the re-init's memset can land in the window. A per-body case cannot be built. The census sections of [PROOF-wcp-menuconfig97.md](PROOF-wcp-menuconfig97.md) stand, and so does its Corollary P1 (one ppTask running handlers), re-justified |
| `wifi_connect_process` 0xfc | `g_ic`+116 | **Conditional proof**: [PROOF-wcp-gic116.md](PROOF-wcp-gic116.md). The direct, indexed and bulk writers are settled without Lemma E (checked against review 62). Premise E is reduced to 2 open rows of 81 ([ESCAPES-gic.md](ESCAPES-gic.md)) |
| `wifi_connect_process` 0x104 | stored STA SSID length (`s_wifi_nvs`+4) | **Analysis debt.** The window holds no call that can run application code (only `wifi_nvs_get`), so the question is other tasks. The writer census of this field includes stores through the NVS item table, whose destination pointers `wifi_nvs_cfg_item_init` keeps in heap memory (ESC_MEM). Closing it needs a heap points-to lemma, which this brief skips. Some census rows for this field are also withheld (private) |
| `wifi_connect_process` 0x274 | stored STA SSID length | **Held (private); see coordinator.** The window contains the hook-reaching WARNING at 0x21c, so nested public-API calls on ppTask are in scope. The value bound of the field under those calls depends on writers in the area of a private lead |
| `sta_rx_eapol` 0x1e2 | `g_ic`+509 | **Draft, held (private); see coordinator**: [PROOF-sta_rx_eapol.md](PROOF-sta_rx_eapol.md). It runs only on ppTask, and its window runs no application code. Most writers are settled by task, and the ESP-NOW writers by the named window W-ESPNOW. Open: `ieee80211_set_tim` (held, private) and the same 2 escape rows. `esp_wifi_set_ap_key_internal` is settled by [CONTEXT-census.md](CONTEXT-census.md) §1, pending review |
| `sta_rx_eapol` 0x1e8 | (only after 0x1e2's other arm) | with 0x1e2 |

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
- [livein.py](livein.py): interprocedural live-in argument registers. It covers flash bodies, ROM-bound names on
  their rev0/rev3/rev101 ROM bodies ([romnames.txt](romnames.txt)), and OS-adapter slot arities
  ([osi_arity.txt](osi_arity.txt)). Output with controls: [livein-esc.txt](livein-esc.txt). It is used by
  [ESCAPES-gic.md](ESCAPES-gic.md).
- [CONTEXT-census.md](CONTEXT-census.md): the task context of ESP-IDF hostapd →
  `esp_wifi_set_ap_key_internal` (settled, pending review) and of transmit →
  `ieee80211_crypto_encap` (narrowed, still open).
- [ff-gic436.txt](ff-gic436.txt): writers and readers of the `wpa_funcs` pointer `g_ic`+436
  (fieldflow census). [ptsto-npm.sh](ptsto-npm.sh) and [entries-npm.txt](entries-npm.txt): the
  pt-channels run that will give the slot and context tables (CONTEXT-census.md §3).
- [pt/](pt/): points-to runs with the fixed tool. npD2 uses the loose entry list. npN uses the C3
  entry list ([pt/entries-c3-np.txt](pt/entries-c3-np.txt), `entries.py --target esp32c3`) with
  otherwise the same options ([pt/run-nar.sh](pt/run-nar.sh)). Results are in CONTEXT-census.md §3.
- [romslotscan.py](romslotscan.py): `net80211_funcs` slot reads in ROM (a cross-check). Output:
  [rom-n80slots.txt](rom-n80slots.txt); with `--cell -1808` (the mesh quick-funcs cell),
  [rom-mqslots.txt](rom-mqslots.txt).
- [mq-slots.txt](mq-slots.txt) ([mqslots.py](mqslots.py)), [ff-meshq16.txt](ff-meshq16.txt),
  [jtcheck.py](jtcheck.py): the `esp_mesh_quick_funcs` census, CONTEXT-census.md §4.
- `cg.py ctx F…`: the roots of F with their invocation classes (used for the "runs only on ppTask" rows).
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
