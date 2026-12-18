<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 03: libcoexist.a

Archive 3 of the snowball method (archive 1, libbtbb, is [snowball 01](../c3-snowball-01/README.md),
which this follows). `libcoexist.a` has 96 bodies, all graded `strong`. Before this slice, 34 were
`whole` from earlier Wi-Fi rounds (c3-reach-01/08/11 and romov-coex-02) and 62 were `candidate`:
51 `linked-reach-unshown`, 10 `rom-bound` and 1 `not-linked-reach-unshown`.

| Outcome | Bodies |
|---|---|
| `whole`, with a reach receipt from a paired board round | 27 |
| proposed **no caller in any C3 configuration** | 23 |
| proposed **GPIO-debug build only; init blocked on the C3 by check_funcs_in_rom** | 6 |
| **blocked, pending the coordinator's ROM-equivalence ruling** (open debt, not a disposition) | 6 |

libcoexist.a is now 61 `whole` and 35 `candidate`. The 35 are in `dispositions.json`, with the callers
found, the sources searched and the gate for each. They are proposals; the ledger keeps them as
`candidate`, and the coordinator decides how to record them.

## Step 1: census

`tools/caller_census.py --archive libcoexist.a` wrote `census.json` (485 s on the build host). It
records, for each body, every relocation naming it in the 15 pinned C3 archives, the transitive roots,
word matches in ESP-IDF v6.1.1 `components/` and `examples/`, and the C3 ROM linker scripts and ROM
ELFs. Most coexistence bodies are called from ESP-IDF C (the Wi-Fi and BT adapter tables, public
APIs), so the census was read together with those sources.

The 62 split into groups by what reaches them:

| Group | Bodies | Route | Result |
|---|---:|---|---|
| A | 10 | Wi-Fi station beside BLE advertising (coex scheme), traced | 8 whole; `coex_deinit`, `coex_core_deinit` proposed no-caller |
| B | 4 | public API called by the app | 4 whole |
| C | 2 | `CONFIG_ESP_COEX_POWER_MANAGEMENT` | 2 whole |
| A + scan | (1) | `coex_schm_get_phase_by_idx`: background scan beside BLE | 1 whole |
| D | 10 | ROM-bound: `C3_ROM_OVERRIDE` | 2 whole, 2 no-caller, 6 blocked |
| E | 11 | external coexistence (BT off), traced | 11 whole |
| F | 6 | `CONFIG_ESP_COEX_GPIO_DEBUG` | 6 proposed gpio-debug-only |
| G | 19 | none found | 19 proposed no-caller (plus 2 from A and 2 from D: 23) |

`coex_dbg_output` was classed `not-linked`, but coex-station links it (IRAM), and a plain call from
`coex_schm_change_phase_impl` enters it on every scheme phase change. It is not gated by a log level.

## Step 2: images

All images are `bench/app-ab/apps/coex-station` built by `bench/app-ab/build.sh`, retail and ours from
the same sdkconfig layers. `tools/check-coex-workload.sh` builds every set and runs the audits:

```sh
. ~/esp/esp-idf/export.sh
sdk/fetch-and-verify.sh && targets/esp32c3/gen/regen-data.py      # a git-archive copy lacks gen/data/
# rig layer (not committed: SSID and a throwaway PSK), applied to every image:
#   CONFIG_APP_WIFI_SSID / CONFIG_APP_WIFI_PASSWORD, CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10,
#   CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_N0=y, CONFIG_APP_BLE_ADV=y,
#   CONFIG_APP_COEX_API=y, CONFIG_APP_COEX_SCAN=y, CONFIG_APP_COEX_TEARDOWN=y
C3_APP_SDKCONFIG=rig.sdkconfig tools/check-coex-workload.sh local/coex "a c d e"
```

| Set | Layers | Images |
|---|---|---|
| a | rig | retail, ours, ours + `wrap_trace.py --first-caller` (14 stems, control `phy_11p_set`) |
| c | rig + `sdkconfig.coex-pm` | the same three, stems of group C |
| e | rig + `sdkconfig.ext-coex` (BT off) | the same three, stems of group E |
| d | rig | ours with `C3_ROM_OVERRIDE=ON C3_ROM_OVERRIDE_ONLY=coex_hw_timer_set;coex_hw_timer_disable`, plain and with `C3_COVERAGE` over libcoexist.a |

The opt-in app options (defaults unchanged):
- `APP_COEX_API`: at boot `esp_coex_version_get()`. After the IP: `esp_coex_preference_set()` WIFI,
  BT, BALANCE, then `esp_coex_status_bit_set/clear()` of the BLE mesh config and traffic bits, one
  second apart. Every wrapper was read: it calls the body directly, with no short-circuit.
- `APP_COEX_SCAN`: one scan while associated. It is passive (no probe requests), uses
  `channel_bitmap` channels 1-6 (never 11), sets `coex_background_scan`, and filters on the test SSID
  so the driver keeps only our AP's record; the list is then cleared.
- `APP_COEX_TEARDOWN`: `GET /teardown` runs `nimble_port_stop`, `nimble_port_deinit`, external coex off,
  `esp_wifi_stop`, `esp_wifi_deinit`.
- `APP_EXT_COEX`: `esp_enable_extern_coex_gpio_pin(EXTERN_COEX_WIRE_3)` on GPIO 4 (request, input),
  5 (priority, input) and 6 (grant, the only output). The board connects nothing to these pins.

`run_ab.py` gained `--after-load-get PATH` (one GET after the load; a non-200 reply fails the run).

`bench/app-ab/build.sh` (and `hybrid.py`'s copy of it) did not configure on this tree: it rewrote
`${CMAKE_CURRENT_LIST_DIR}/../`, but the baseline moved to `targets/esp32c3/baseline/` and uses
`../../../`. It is fixed in its own commit and verified by `bench/app-ab/test_wrapper_paths.py`,
which runs build.sh's own sed line over the baseline CMakeLists and fails on the old rewrite.

### Audits

`audits-and-limits.json` has every flashed image's SHA-256 and the audits of each ours build
(a, a-traced, c, c-traced, e, e-traced, d-plain, d-coverage):
- link owners: 0 retail-owned, 0 of unknown owner;
- `blob_bytes --require-no-code` and `--require-out` (the archive-out list): 0 bytes of retail radio code;
- placement: 0 misplaced;
- data_verify: 0 retail data, 0 uncovered;
- bt_regions (BT on): 0 problems.

`graded_built_audit` over the 8 builds: **PASS, 0 findings**, with `runs_from` 0 on the override builds.
Before `graded_built_audit` was fixed (its own commit), the same builds gave 16 findings, all
`MISMATCH free_bss_info` / `clear_bss_queue` against `{free,clear}_bss_candidate.c`. Those copies are
byte-identical to the ledger sources. `staged_origins()` looked only under `BUILD/esp-idf/`, but an
app-ab build stages them at the build root. `StagedOriginsTest` covers both locations and a modified
copy, which is still flagged.

A second app-ab assumption showed up when `tools/check-coex-workload.sh` ran in a fresh, deeper
directory (`local/coex-check/<set>`). `source_root()` took the repository as `parents[2]` of the CMake
project, so every body read as a mismatch (16,684 false findings). It now finds the repository by its
ledger (`SourceRootTest`), and that script run is PASS, 0 findings. The script's run from scratch, all
four sets with every audit, took 7 min on the build host.

## Step 3: board rounds

One ESP32-C3 SuperMini (rev v0.4) as a station of a host AP: AR9271, channel 6, fixed at 0 dBm, a
locally administered BSSID, WPA2 with a throwaway PSK. Board Wi-Fi is capped at 10 dBm and BLE is at
0 dBm. BLE advertises only; scan mode is not used, because its peer table would store other devices'
addresses. Each image:
1. boots and joins;
2. stays idle for 12 s while the coex API steps run;
3. carries the HTTP load (20 hello, 4 × 64 KiB blob, 10 echo, every byte verified);
4. gets `GET /teardown`;
5. prints `APP teardown settled`.

`tools/coex_round_reduce.py` reduces each round to `outcome.json` and `run.json`. The pass list is
each image's own step lines (`APP ble/coex/extcoex/teardown`, board-specific values removed).
`pass_markers_match` requires all three images to print the same list.

| Round | retail | ours (plain) | instrumented | Steps match | Reached |
|---|---|---|---|---|---|
| `coex-a-trace-20261218T024437` | passed | passed | passed | yes (18) | 12 |
| `coex-c-pm-trace-20261218T022417` | passed | passed | passed | yes (17) | 2 |
| `coex-e-extcoex-trace-20261218T023456` | passed | passed | passed | yes (12) | 11 |
| `coex-d-romov-cov-20261218T023952` | passed | passed (override) | passed (override + coverage) | yes (18) | 2 |
| `coex-d-romov-full-failed-20261218T022646` | passed | passed | **failed** | no | (not used) |

Trace results (`tools/wrap_trace_report.py --tail-chains`):
- **The control stayed empty** in every round: `phy_11p_set`, linked and wrapped. No traced body reads
  t0-t6 on entry.
- **a:** 12 attributable:
  - `coex_schm_curr_phase_get`, `_interval_get`, `_process_restart`, `_get_phase_by_idx`: their
    `esp_adapter.c` wrappers;
  - `coex_schm_timeout_process` ← `timer_process_alarm` (indirect);
  - `coex_schm_change_phase` ← tail via `coex_schm_process_restart`;
  - `coex_dbg_output` ← `coex_schm_change_phase_impl`;
  - `coex_update_lpclk_interval` ← `btdm_low_power_mode_init`;
  - `coex_version_get` ← `esp_coex_version_get`;
  - `coex_preference_set` ← `esp_coex_preference_set`;
  - `esp_coex_status_bit_set/clear` ← the app.

  `coex_deinit` and `coex_core_deinit` stayed empty although `esp_wifi_deinit` ran (see dispositions).
  `coex_schm_get_phase_by_idx` is entered only when `scan_op_end` returns to the home channel during
  a coex background scan. Rounds without the multi-channel scan did not reach it.
- **c:** `coex_schm_flexible_period_get/set` ← their adapter wrappers.
- **e:** 11 attributable; 3 by the tail rule (`ic_set_extern_coex` via `esp_coex_external_set`;
  `ic_stop_extern_coex` and `hal_disable_extern_coex` via `esp_coex_external_stop`).
- **d:** `coex_hw_timer_set` ← 0x40045d1c and `coex_hw_timer_disable` ← 0x40045d64. In the rev3 ROM
  (the chip is v0.4) these are inside mask-ROM `coex_core_request` and `coex_core_release`. Each makes
  a `jalr` through the ROM table slot that our `coex_rom_osi_funcs_init` C fills with our bodies.

**Why D used `C3_ROM_OVERRIDE_ONLY`.** The first D round used the full override (`C3_ROM_OVERRIDE=ON`,
`C3_ROM_OVERRIDE_BT=ON`):
- the plain image left 18 KB of free heap and passed, slowly (load 83.6 s against about 12 s retail);
- the coverage image ran at 1.7 KB free (minimum 872 B) and failed the load.

Overriding only the two reachable bodies keeps the heap of a normal image.

## Proposed dispositions (`dispositions.json`)

**No caller in any C3 configuration (23).**
- These 12 have no reference in any pinned C3 archive, ESP-IDF source or C3 ROM:
  `coex_dbg_set_log_level`, `coex_hw_timer_force`, `coex_hw_timer_unforce`, `coex_is_running`,
  `coex_pti_set`, `coex_rom_osi_funcs_deinit`, `coex_schm_deinit`, `coex_schm_status_get`,
  `esp_coex_i154_funcs_md5_check`, `phy_acquire_grant_protect`, `phy_release_grant_protect`,
  `esp_coex_external_get_wire_type`.
- `coex_core_pti_set` is called only by `coex_pti_set`.
- These 3 have only a prototype in `esp_coexist_internal.h`: `coex_schm_curr_phase_idx_get/set`,
  `esp_coex_adapter_funcs_md5_check`.
- These 3 are called only by `controller/esp32/bt.c` and `porting_btdm`, neither built for the C3:
  `coex_register_wifi_channel_change_callback`, `coex_wifi_channel_get`, `coex_version_get_value`.
- `coex_deinit`, `coex_core_deinit`: only the `_coex_deinit` adapter slot (offset 0x184) could call
  `coex_deinit`.
  - No pinned C3 archive loads that offset from any base but `sp`.
  - `esp_wifi_deinit`, `esp_bt_controller_deinit` and `esp_coex_adapter_register` never call it.
  - The reconstructed Wi-Fi uses `_coex_enable/_disable` only.
  - The board round corroborates this.
- `coex_bt_request`, `coex_bt_release`: ROM-bound, with no linked caller even in the override image.
  - In the rev0, rev3 and rev101 ROM ELFs, the only reference is each body's jump-table thunk.
  - Nothing calls the thunks.
  - No ROM word holds either address, and no `lui`/`addi` pair builds one.
  - ESP-IDF calls them only from `controller/esp32/bt.c`.

**GPIO-debug build only (6):** `coex_set_gpio_debug_cb`, `coex_gpio_debug_matrix_init/config`,
`coex_gpio_debug_max_event_get`, `coex_hw_debug_matrix_init/config`.
- The only public entry, `esp_coexist_debug_init()`, returns `ESP_ERR_INVALID_STATE` on the C3 before
  reaching any of them: `check_funcs_in_rom()` finds `ppTask` in mask ROM (0x40001720 in both images).
- `esp_coexist_gpio_debug_matrix_config()` would reach two of them, but no ESP-IDF header declares it,
  so it is not public API. All 6 are therefore dispositions (coordinator ruling 2026-12-17).
- This build's debug IO 0 also defaults to GPIO19, the USB pin.

**Blocked: pending the ROM-equivalence ruling (6), open debt:** `coex_core_pti_get`,
`coex_core_request`, `coex_core_status_get`, `coex_schm_interval_set`, `coex_schm_lock`,
`coex_schm_unlock`.
- `tools/rom-override/rom_override.py` lists them in `PENDING_EQUIV` (rom-equiv-triage-04), so no
  override image runs their C.
- The coordinator owns that ruling.

## Shared files changed in this slice

- `bench/app-ab/build.sh`, `bench/app-ab/hybrid.py`: the `../../../` rewrite (own commit), with
  `bench/app-ab/test_wrapper_paths.py`.
- `tools/graded_built_audit.py`, in two commits:
  - `staged_origins()` also checks the build root (`StagedOriginsTest`);
  - `source_root()` finds the repository by its ledger (`SourceRootTest`).
- `bench/app-ab/apps/coex-station`: `APP_COEX_API`, `APP_COEX_SCAN`, `APP_COEX_TEARDOWN`,
  `APP_EXT_COEX`; `esp_coex` in `PRIV_REQUIRES`; `ble_load.c` builds with BT off; new layers
  `sdkconfig.coex-pm`, `sdkconfig.ext-coex`. Defaults unchanged.
- `bench/app-ab/run_ab.py`: `--after-load-get`.
- New: `tools/check-coex-workload.sh`, `tools/coex_round_reduce.py`.

## Cost of this archive

| Step | Time |
|---|---|
| Reading, census by hand and grouping (before the board) | ~45 min |
| `caller_census.py` (build host) | 485 s |
| Builds per set (retail + ours + traced, incremental) | 35-70 s |
| `tools/check-coex-workload.sh`, all four sets from scratch, with audits | 7 min |
| Board: each paired round (3 images) | 2.5-3 min; full-override D round 8 min |
| ROM and adapter-slot searches, dispositions | ~40 min |
| Receipts (`reach_receipts.py promote`) and evidence | ~30 min |
| One-off fixes (build.sh, graded_built_audit, app options) | ~50 min |
