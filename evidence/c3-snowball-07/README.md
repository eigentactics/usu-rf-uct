<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 07: libpp.a, batch 1, the feature batch, traced rounds and batch 3

`libpp.a` (cc2a0cf5) has 920 bodies. Before this batch 480 were outstanding:
- 459 `candidate`: 334 linked-reach-unshown, 89 reach-unclear, 31 rom-bound, 3 not-linked,
  plus 2 rom-bound partial;
- 21 `whole` but `partial`.

The coordinator asked for batches of about 100. This first batch came out at 13 bodies, all now
`whole`: 11 by the override method and 2 by trace. The section "Why so few" below explains the
size.

## Census

`census.json` summarises `tools/caller_census.py --archive libpp.a` for the 480 outstanding
bodies. Each body has its callers, roots, ESP-IDF references (C3 sources apart from other chips'
ROM linker scripts), ROM linkage and a group. Lists longer than 8 are cut, with a `_total`
count. The full dump stays local.

| Group | Bodies |
|---|---:|
| linked in the cumulative diagnostic (default or light-sleep build) | 138 |
| no C3 caller or reference | 194 |
| archive callers, not linked | 80 |
| ROM (ROM linker script or ROM ELF symbol) | 42 |
| `whole`, `partial` (strength only) | 21 |
| C3 source reference only | 5 |

"Linked" means the archive-out build of the cumulative Wi-Fi diagnostic links the body.
- The build is `tools/check-wifi-workloads.sh` with `C3_EXTRA_WORKLOADS`, `C3_CANDIDATE_WORKLOADS`
  and `C3_REACH_WORKLOADS`; `C3_LIGHT_SLEEP` added 4 more.
- That build links only what something calls.

## Rounds

All rounds used the same rig and setup:
- the lane's ESP32-C3 board, with the rig's USB Wi-Fi card as test AP;
- channel 6, WPA2, a throwaway SSID and PSK, AP at 0 dBm, board at 10 dBm or less;
- the diagnostic's existing phases (extra, candidate and reach workloads, SoftAP client);
- `tools/capture-passive-pair.py` with `--no-restore` and no sniffer.

The board's flash was saved before the first write.

| Round | Source image | Result | New libpp `whole` |
|---|---|---|---:|
| `libpp-cov-wpa2-softap-20261218T092604` | ours, `C3_COVERAGE` over libpp, 194 pass-through bodies excluded (`tools/coverage_unsafe.py`) | retail and source passed | 0 (see `offchan_in_progress` below) |
| `libpp-trace-wpa2-softap-20261218T093259` | ours with `tools/wrap_trace.py` trampolines (45 wrapped; control `phy_11p_set` empty) | both passed; 4 seen, 2 attributable | 2 (trace) |
| `libpp-romov-cov-wpa2-softap-20261218T094708` | ours with `C3_ROM_OVERRIDE` and coverage (libpp plus rom-override sources) | both passed | 11 (override) |

The ROM-override image's first run, at 20261218T094016, had a flake and is not used:
- retail failed "no reconnect" after the workload's deliberate disconnect: the station did not
  rejoin the test AP in time;
- the source image passed the same run;
- the rerun above passed both.

**Override method.** These 11 bodies ran as C only in the `C3_ROM_OVERRIDE` image: lmacProcessTxTimeout,
lmacDiscardFrameExchangeSequence, ppEnableQueue, RC_GetDuration, RC_GetAckTime, RC_GetCtsTime,
hal_mac_rx_get_last_dscr, hal_mac_is_txq_valid, hal_mac_set_txq_invalid, hal_mac_txq_disable and
hal_mac_tx_set_cca.
- In a default image, mask-ROM `ppTask` and the pp timer table do not reach our copies.
- The reach is therefore recorded as `reached-romov-libpp.json`, which `tools/reach_receipts.py`
  reads as method `override` (`rom_override.REACHED` and `OVERRIDE_RUNS`), not as coverage.
- That round's directory has its `run.json` and `outcome.json` only.
- `lmacDisableTransmit` and `hal_crypto_get_key_entry` were reached by trace in the default image.

`offchan_in_progress@lmac.o` was entered in the default coverage round. Its symbol name is
ambiguous: `collect` refuses name attribution for such bodies under coverage and override. So it
stays `candidate` until a trace round attributes it by address.

## Why so few

The cumulative image links 138 of the candidates, but the workload calls very few of them.
- **Mask-ROM dispatch.** Many are handlers dispatched from mask-ROM `ppTask` or the pp timer table.
- **Features the workload never turns on:**

  | Feature | Bodies |
  |---|---:|
  | BLE+Wi-Fi coexistence power-save slices | 16 |
  | TBTT, TSF and "dream" timers | 15 |
  | beacon monitor and miss | 13 |
  | connectionless wake | 6 |
  | beacon offset | 8 |
  | noise check | 6 |
  | FTM and CSI | 8 |
  | lmac TX-error paths | 9 |

The next batch adds small opt-in feature workloads for these (coordinator ruling 2026-12-18). All
use channel 6, 10 dBm or less and our own AP:
- coexistence power save with BLE advertising (no scan);
- beacon miss, by taking our AP down for about 10 s;
- maximum modem sleep with a listen interval;
- connectionless wake with ESP-NOW broadcast from a single board;
- CSI, counting frames only;
- the WPA3/PMF AP profile.

FTM (needs a responder), LR rates and the lmac error paths are open debt unless they come for free.

## Feature batch (37 bodies)

These workloads were approved by the coordinator on 2026-12-18. They ran on the same rig, all on
channel 6, with the board at 10 dBm or less and our own AP. Every image in every round passed with
identical step lists.

| Round | Workload | Images | New libpp `whole` |
|---|---|---|---:|
| `libpp-feat-cov-wpa2-20261218T104002` | `bench/app-ab/apps/pp-features` against WPA2 | retail, ours, coverage, override+coverage | 23 (coverage) |
| `libpp-feat-cov-sae-20261218T104917` | the same against WPA3-SAE (the board joined with authmode 6, PMF) | same | (the same 23) |
| `libpp-feat-romov-sae-20261218T104917` | the SAE round's ROM-override image | same | 4 (override) |
| `libpp-coex-cov-wpa2-20261218T111025` | `apps/coex-station`: BLE advertising, no scan; Wi-Fi in default power save; coex API and background scan; teardown | retail, ours, coverage | 10 (coverage) |

`pp-features` phases, in order:
- maximum modem sleep with listen interval 3;
- beacon miss: the board asks, and the rig takes its own AP down for 10 s and brings it back
  (`bench/app-ab/pp_round.py`; the station lost beacons, reason 200, and reconnected);
- CSI on for 20 s, counting only frames whose source is the AP's BSSID;
- ESP-NOW broadcast on channel 6 from this board alone, with a connectionless wake interval.

Its `sdkconfig.defaults` turns on the Kconfig gates `ESP_WIFI_CSI_ENABLED`,
`ESP_WIFI_SLP_BEACON_LOST_OPT` and `ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE` (beacon offset).

What the rounds reached:
- **Coverage, default image:**
  - CSI: ic_set_csi, ic_csi_set_config, ic_register_csi_rx_cb, wdev_set_csi_rx_cb, hal_mac_set_csi;
  - beacon monitor and miss: pm_beacon_monitor_configure, ic_beacon_monitor_configure,
    pm_beacon_monitor_tbtt_allowed, pm_beacon_miss_exceeded_wakeup_disabled;
  - beacon offset: pm_beacon_offset_init, pm_beacon_offset_funcs_init, pm_beacon_offset_is_enabled,
    pm_beacon_offset_is_sampling, pm_beacon_offset_sample, pm_beacon_offset_sample_start,
    pm_beacon_offset_add_total_counter;
  - connectionless wake: pm_connectionless_module_set_wake_interval,
    pm_connectionless_wake_interval_timeout and its process, pp_timer_connectionless_wake_interval;
  - "dream": pm_dream_timeout and its process, pp_timer_dream.
- **Coex round:** pm_coex_restart_timeout, pm_coex_slice_timeout_process, pm_coex_slice_wifi_timeout,
  pm_coex_update_wifi_time_slice_state, pm_on_coex_start, pm_on_coex_schm_process_restart,
  pp_timer_coex_restart and pp_timer_coex_slice. Two lmac error paths came for free:
  lmacProcessCollisions_task and lmacProcessTxRtsError.
- **Override (SAE round's ROM-override image only):** pm_beacon_monitor_timeout and its process,
  pp_timer_beacon_monitor, pm_beacon_offset_add_loss_counter. These are recorded in
  `reached-romov-libpp-feat.json`, registered like batch 1's.

Before round C, the board still had the cumulative diagnostic's partition table, whose 1 MB factory
partition cannot hold coex-station. The first coex attempt therefore did not boot in any image, and
is not used. The app-ab bootloader and partition table were flashed, and the rerun above passed.

### Open debt (not reached; one line each)

- **FTM** (hal_mac_ftm_get_t3, wDev_ftm_*, wDev_record_ftm_data*): needs an FTM responder; the rig's
  card cannot be one.
- **LR / 11b rate tables** (rcLoRaRate2SchedIdx, rc11BRate2SchedIdx, rcGet11*HighestRateIdx): need an
  LR peer or fixed 11b/11g rate steps that this workload does not set; open.
- **PMF hardware management decryption** (hal_crypto_mgmt_rx_enabled, wdev_is_mgmt_hwdecr_enabled,
  ic_is_mgmt_hwdecr_enabled): the SAE round joined with PMF but did not enter these. Open: they may
  need protected management frames (deauth or action) received from the AP.
- **lmac error paths** still open (lmacStopTransmit, lmacProcessTxseckiderr, lmacProcessTxopQComplete):
  need real collisions, key errors or TXOP sequences.
- **Coex scheme handlers** dispatched from mask-ROM ppTask (pm_coex_schm_process, pm_coex_go_to_sleep
  and others): need a ROM-override image with BT. In snowball 03 that left too little heap, so they
  are open.
- **TBTT/TSF timer path** (pm_on_tsf_timer, pp_timer_tbtt, pm_beacon_monitor_tbtt_*): not entered,
  even with maximum modem sleep and ROM override; open.
- **Pass-through bodies** in these workloads (for example wdev_csi_rx_process) are uninstrumented
  by coverage. A traced round of the same workloads is the next step.

## Traced rounds (17 bodies)

The same pp-features (WPA2) and coex-station workloads ran again with `tools/wrap_trace.py`
trampolines over libpp's pass-through bodies. Coverage cannot instrument those bodies.

| Round | Wrapped | Seen | Attributable | New libpp `whole` |
|---|---:|---:|---:|---:|
| `libpp-feat-trace-wpa2-20261218T113852` | 51 | 15 | 12 | 12 |
| `libpp-coex-trace-wpa2-20261218T114119` | 48 | 9 | 6 | 5 (+1 shared) |

In both rounds retail and traced passed with identical lists, and the control `phy_11p_set` stayed
empty.

New `whole` bodies:
- wdev_csi_rx_process;
- pm_send_probe_start and pm_send_probe_stop;
- the beacon-offset check, reset and deinit;
- ic_beacon_offset_configure;
- pm_enable_dream_timer;
- pm_beacon_add_loss_counter, pm_beacon_add_total_counter and pm_beacon_monitor_tbtt_stop;
- pm_coex_set_reconnect_policy;
- four ROM-independent coex scheme handlers: pm_coex_schm_process, pm_coex_schm_process_restart,
  pm_coex_recalculate_wifi_time_slice and pm_coex_separate_connectionless_window;
- pm_coex_restart_timeout_process.

## Batch 3: dispositions (proposal, `dispositions.json`)

There are 200 proposals: 198 `no-c3-caller` and 2 `gpio-debug-only`. The ledger keeps them as
`candidate`; the coordinator decides how to record them.

`reloc_graph.py` reads every relocation in all 17 pinned C3 archives and attributes each one to the
symbol covering its offset. A reference from a shared section (libpp's `.wifi0iram.N`, callback
tables) therefore names its function or table. Known positives are found:
- `sms4_encap`, from table `sms4`;
- `agg_cli_init`, from table `bt_mesh_agg_cli_cb`;
- `wapi_get_bssid`;
- `hal_beacon_ie_crc_set`, from `wdev_mac_special_reg_load` through a `.wifi0iram` section;
- `sc_PackCallback`.

`reloc-graph.json` lists every candidate's referrers. A body is `no-c3-caller` when all of these
hold:
- it has no ROM linker-script line and no ROM ELF symbol;
- no C3 ESP-IDF source references it;
- no image this lane built links it (the cumulative diagnostic with and without light sleep and
  ROM override, pp-features, coex-station);
- every referrer is itself in the set. The set is closed under referrers.

The proposals break down as:
- **194 have no referrer at all.** Where ESP-IDF names a body only in other chips' ROM linker
  scripts (ESP32-C2, C5, C6, C61, S31, ...), each entry lists those files.
- **4 are dead chains.** Each one's only referrer is a referrer-less body in the set:
  - bb_intr_handl ← ic_bb_check_noise_init
  - rc_get_G6M_sched ← ic_get_G6M_sched
  - trc_get_80211_tx_rate_config ← ic_get_80211_tx_rate_config
  - tsf_hal_set_counter_value ← tsf_hal_set_time
- **`rotr`:** the only ESP-IDF match is wpa_supplicant's own `static inline rotr` in `aes_i.h`,
  a different function.
- **2 are `gpio-debug-only`** (wifi_set_gpio_debug_cb, wifi_gpio_debug_max_event_get). Their only
  caller is `esp_coex/src/coexist_debug.c` (CONFIG_ESP_COEX_GPIO_DEBUG), whose init returns early on
  the C3. This is the same ruling as snowball 03.

## What is left (192 candidates besides the 200 proposals)

| Group | Bodies | Next step |
|---|---:|---|
| linked, never called by the workloads so far | 104 | lmac error paths, FTM, LR/11b rates, PMF mgmt decryption, TBTT/TSF, ROM-dispatched handlers (open debt above) |
| ROM-linked (ROM linker script or ROM ELF symbol) | 44 | blocked on the ROM-equivalence ruling unless an override image reaches them |
| behind public or internal Wi-Fi APIs | 35 | an API-sweep phase: rate configuration, promiscuous filters, sleep parameters, mac sleep, TX-done callback, listen-interval update |
| mesh | 7 | a mesh workload (needs a second board?) |
| internal APIs with no ESP-IDF caller | 2 | esp_mesh_set_6m_rate, esp_wifi_enable_easy_fragment: the API sweep |

## For the coordinator: out-of-fence candidates

The override round also entered 11 candidates in libnet80211, the Rust lane's fence. They are not
promoted here. Each is listed with its first caller:
- ampdu_dispatch_all (ieee80211_ampdu_reorder)
- ampdu_dispatch_as_many_as_possible (ieee80211_ampdu_reorder)
- ampdu_dispatch_movement (ampdu_dispatch_upto)
- ampdu_dispatch_upto (ieee80211_ampdu_reorder)
- chm_is_at_home_channel (ieee80211_mgmt_output)
- ieee80211_align_eb (ieee80211_encap_esfbuf)
- ieee80211_ampdu_start_age_timer (ieee80211_ampdu_reorder)
- ieee80211_crypto_encap (ieee80211_encap_esfbuf)
- ieee80211_gettid (sta_input)
- ieee80211_set_tx_desc (ieee80211_send_probereq)
- ieee80211_set_tx_pti (ieee80211_send_probereq)

## Commands

```sh
# images (build host; rig layer with throwaway SSIDs/PSKs, not committed)
C3_EXTRA_WORKLOADS=ON C3_CANDIDATE_WORKLOADS=ON C3_REACH_WORKLOADS=ON C3_SOFTAP_CLIENT=ON C3_MAX_TX_POWER_DBM=10 \
  C3_COVERAGE=ON C3_COVERAGE_ARCHIVES="libpp.a;$(python3 -B tools/coverage_unsafe.py libpp.a --exclusions | tr '\n' ';')" \
  tools/check-wifi-workloads.sh                                          # coverage image
tools/wrap_trace.py --elf <coverage ELF> --archive libpp.a --stems <pass-through stems> --control phy_11p_set \
  --first-caller --out <wrap dir>                                         # then C3_WRAP_TRACE_DIR=<wrap dir>
C3_ROM_OVERRIDE=ON C3_COVERAGE=ON C3_COVERAGE_ARCHIVES="libpp.a;rom-override;<exclusions>" tools/check-wifi-workloads.sh
# rig
tools/capture-passive-pair.py --channel 6 --security wpa2-ccmp --softap-client --ap-tx-power 0 --no-restore ...
tools/coverage_report.py / tools/wrap_trace_report.py --tail-chains; tools/reach_reduce.py
tools/reach_receipts.py promote --fixture c3-snowball-07 --archive libpp.a --date 2026-12-18 --label "C3 snowball 07"
```

Each image set (retail plus source) took about 5 minutes to build on the build host, and each
paired round about 5 to 6 minutes on the board.
