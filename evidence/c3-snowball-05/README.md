<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 05: libphy.a

There are 123 outstanding bodies: 101 `linked-reach-unshown`, 6 `not-linked-reach-unshown`,
12 `rom-bound` and 4 `whole`+`partial`.

## Census

`census.json` is a trimmed form of the output of `tools/caller_census.py --archive libphy.a`, run
over all 293 libphy bodies. Outstanding bodies keep their callers, roots, ESP-IDF references and
group; bodies already `whole` keep their callers and group. The tool regenerates the full output.
The tool now indexes the ESP-IDF source tokens and caches the results, so the run takes
seconds rather than most of an hour.
- Its output is the same as the old search's. The libwapi census is byte-identical to the one in
  `evidence/c3-snowball-04`.
- The libbtbb census has the same content as `evidence/c3-snowball-01`'s. Only the order of a few
  ESP-IDF reference lines differs, because `os.walk` lists directories in a different order now.

The 118 non-whole bodies fall into these groups (a first sort; each disposition will get its own
evidence):

| Group | Bodies | What the census shows |
|---|---:|---|
| A | 23 | No relocation names the body in any pinned C3 archive, and no ESP-IDF reference |
| B | 15 | No archive caller. ESP-IDF references are mostly other chips' ROM linker scripts; `phy_eco_version_sel` (`phy_init.c`, ESP32-S2 only) and `phy_reg_check` (an 802.15.4 example) are the exceptions |
| C | 29 | Every root is in the RF-test / certification path (`run_rftest_case`, `esp_phy_wifi_tx`/`rx`, `esp_phy_ble_*`, `esp_en_retest`, ...) |
| D | 40 | Other roots: Wi-Fi/BT init and tracking, CSI configuration, antenna (`ant_rx_cfg`/`ant_tx_cfg` via `esp_phy_set_ant`), temperature sensor, mesh |
| rom-bound | 12 | `blocked-rom-equiv` unless shown otherwise |

## Proposed dispositions (`dispositions.json`; ledger untouched until the coordinator rules)

**no-c3-caller (38 bodies: group A, 23, and group B, 15).**
- `reloc-search.txt` (`evidence/c3-snowball-04/reloc_search.py`): 0 relocations in any section of
  the 17 pinned C3 archives name any of these bodies or their own sections. The same search finds
  the data-table controls `sms4_encap` (`.data.sms4`) and `agg_cli_init` (`.srodata`).
  - ROM function tables patched at run time (`phy_get_romfunc_addr`) would show up as relocations;
    none names these bodies.
- None has a C3 ROM linker-script line or a C3 ROM ELF symbol.
- Group B's ESP-IDF references:
  - 12 bodies: only other chips' ROM linker scripts.
  - `phy_set_wifi_mode_only`: a header declaration only.
  - `phy_eco_version_sel`: `#if CONFIG_IDF_TARGET_ESP32S2` in `phy_init.c`.
  - `phy_reg_check`: an 802.15.4-only example.

**cert-test-only (29 bodies: group C).**
- Every transitive root is defined in `librftest.a`: `run_rftest_case`, `esp_phy_rftest_init`,
  `esp_phy_wifi_tx`/`rx`/`tx_tone`, `sw_chan_test`, `esp_en_retest` and `crystal_test`.
- `components/esp_phy/CMakeLists.txt` links `librftest.a` only with
  `CONFIG_ESP_PHY_ENABLE_CERT_TEST` (default n).

## Group D, round 1: local PHY workload (`C3_PHY_LOCAL=ON`, opt-in)

The workload is `targets/esp32c3/baseline/main/ble_phy_local.c`, which replaces BLE in the BLE
diagnostic image. The image layers `sdkconfig.phy` (`CONFIG_ESP_WIFI_CSI_ENABLED=y`), and
`check-ble-workload.sh` checks that option in the built sdkconfig. The run:
- starts Wi-Fi in STA mode on channel 1 with a 10 dBm cap, reads both back, and never connects;
- calls `esp_phy_get_ant`, then `esp_phy_set_ant` with the same default configuration, with no
  antenna GPIO;
- calls `esp_wifi_set_csi_config` twice and turns CSI on and off, with no receive callback;
- runs one passive scan of channel 1 and reads no result;
- idles for 20 s, then stops and deinitialises Wi-Fi, and runs a second start/stop cycle.

Paired archive-out round `phy-local-trace-20261218T013703`:
- retail, removed-plain and removed-traced all passed, with identical markers;
- audits: archive-out libphy OUT, 0 retail-owned, 0 retail code bytes, data-verify, bt-regions
  and graded-built;
- the traced image wraps the 23 linked group-D candidates (first-caller);
- 9 were reached and attributed: `ant_dft_cfg`, `ant_rx_cfg` and `ant_tx_cfg` from IDF's
  `phy_ant_update` (`esp_phy_set_ant`); `ant_wifirx_cfg` and `ant_wifitx_cfg` from
  `ant_rx_cfg`/`ant_tx_cfg`; `ant_btrx_cfg` and `ant_bttx_cfg` (tail via `ant_rx_cfg`/`ant_tx_cfg`);
  `phy_chan_dump_cfg` and `phy_chan_filt_set` from libnet80211's `ic_csi_set_config`.

The traced build does not wrap the names ESP-IDF's `components/esp_phy/src/phy_override.c` defines
itself: `phy_get_tsens_value`, `phy_set_tsens_power`, `phy_set_pwdet_power`,
`phy_i2c_enter_critical` and `phy_i2c_exit_critical`. In a C3 build those symbols resolve to
ESP-IDF's definitions, not libphy's, so a trace of them would not show the libphy body. Wrapping
the weak declaration jumped to 0 in the first traced build.

## Group D dispositions (coordinator rulings, 2026-12-18; `dispositions.json`, `reloc-search-2.txt`)

- **no-c3-caller (transitive), 3 bodies.** Each one's only relocations come from a root that
  already has an approved no-c3-caller disposition:
  - `get_rfrx_sat`: from `rfrx_sat_check`;
  - `tx_state_set`: from `esp_tx_state_out`;
  - `wifi_rifs_mode_en`: from `phy_rx_rifs_en`.
- **cert-test-only (mixed roots), 4 bodies: `phy_set_freq`, `phy_set_rate`, `start_tx_tone`,
  `target_power_backoff`.** Every caller is either in `librftest`/`libbttestmode` (linked only with
  `CONFIG_ESP_PHY_ENABLE_CERT_TEST`) or a body that is itself cert-test-only or no-c3-caller.
  `dead_roots` records `pa_reg_opt` and `get_rx_tone_pwr` (librftest): no relocation names them,
  and nothing in ESP-IDF references them.
- **superseded-by-esp-idf (new kind, paid off), 8 bodies.**
  - Direct, 5 bodies: `phy_get_tsens_value`, `phy_set_tsens_power`, `phy_set_pwdet_power`,
    `phy_i2c_enter_critical` and `phy_i2c_exit_critical`. libphy defines each one weak (`nm`: W).
    `components/esp_phy/src/phy_override.c` defines them strong, and `CMakeLists.txt:91` forces it
    into every link (`-u include_esp_phy_override`), so the retail body is never in a C3 image.
  - Transitive, 3 bodies: `tsens_temp_read1`, `tsens_dac_cal1` and `tsens_dac_to_index`. Their
    only caller chain starts at libphy's weak `phy_get_tsens_value`.
- **Still open in D:** `chan14_mic_cfg` and `phy_11p_set`, which `chip_v7_set_chan` calls only when
  PHY parameter bytes +230 / +239 are non-zero; their source is not traced yet.

## Group D, rounds 2 and 3

**Round 2: `phy-local-lr-trace-20261218T020149`** (paired, archive-out; all three images passed with
identical markers).
- The workload's second Wi-Fi session now sets the station's protocol to 11b/g/n plus LR (Espressif
  long range) before start, then runs one passive scan of channel 1 and reads no result.
- `phy_enable_low_rate` was reached from `hal_mac_enable_low_rate` (`jal`).
- Round 1's images were built before this change; its `run.json` describes the workload it ran.

**Round 3** (diagnostic, no receipt): the existing `C3_BLE_ADV_ONLY` workload with libphy wrapped.
- It passed paired but reached nothing attributable.
- `rom1_txpwr_cal_track` was entered only by a tail jump from the ROM's `rom_bt_track_tx_power`, and
  in round 2 from `rom_wifi_track_tx_power`, both via `phy_param_track_tot`. A tail entry does not
  count.

## More dispositions and grades (2026-12-18, coordinator rulings)

- `chan14_mic_cfg`: no-c3-caller (conditionally dead). `phy_11p_set`: cert-test-only. They are gated
  on `phy_param` +230 and +239, whose initial bytes are 0 and whose only writers are
  `chan14_mic_enable` (no caller) and `phy_11p_set` itself (enabled only by `run_rftest_case`).
  `phy-param-flags/romscan-out.txt` shows that no ROM constant-address store reaches `phy_param`;
  known positives in the ROM's own `.bss` are found.
- `rom1_txpwr_cal_track`: blocked-rom-equiv. It is only ever tail-entered from mask-ROM
  `rom_wifi_track_tx_power`/`rom_bt_track_tx_power`. A `C3_ROM_OVERRIDE` diagnostic round did not
  change this.
- Open (debt): six tracking bodies were not entered in a 20 s window: `rfcal_track`,
  `rx_table_track`, `rom2_ulp_code_track`, `rom2_ulp_ext_code_set`, `bt_track_pll_cap` and
  `ram1_bt_track_pll_cap`. Six calibration-data bodies are also open: `chip_v7_set_chan_offset`,
  `phy_freq_correct`, `get_iq_value`, `phy_rfcal_data_check_value`, `rf_cal_data_recovery` and
  `rom1_get_rate_fcc_index`. `register_chipv7_phy` reaches them only for certain calibration
  modes, stored-data checks or a `phy_param`+286 flag. No NVS erase was done.
- `set_rx_sense`: partial -> strong. Its searched pool was regenerated (18/20 sites both ways), and
  the remaining sites 0x1cc and 0x206 were reviewed infeasible (infeasible-review-04,
  `set_rx_sense-review/`).
- Parked: `bias_dreg_i2c_set`, `rom_agc_reg_init` and `rx_agc_reg_opt`. Their `verify.py`
  exemption entries list section-wide sites, and the offset convention of those entries is a
  question for the coordinator.
