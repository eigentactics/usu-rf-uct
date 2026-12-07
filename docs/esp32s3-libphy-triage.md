<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-S3 libphy: triage of the bodies that are not `strong`

Date: 2026-12-06, after survivor review 04 (libphy 207 `strong` of 289). This page accounts for the
82 libphy bodies without a `strong` entry. Each one runs retail code in the recommended
configuration (`docs/esp32s3-deployment.md`).

**Scope decision (owner, 2026-12-06).** Deliverable 2 finishes only the cheap closes. The rest is
parked with the reason given here, and stays retail. Reach work (deliverable 3) waits for deployment
firmware worth testing.

**What the counts mean.** They come from fresh dual-engine preflights at 80473db4, from
`verify.py --held` for held fixtures. An *unclassified survivor* is a retail mutant that no case
kills and no reviewed argument classifies. While a body has any, its fixture is held and the body
cannot become `strong`. Each one needs a case that kills it, or an argument that a reviewer other
than its author approves. Every held body also needs a graded-source fixture validation. The last
column says whether the 4b image linked the retail body (`linked`), or whether the ROM copy runs or
the app does not reference it.

## Next closes: cheap (6)

These need one more review batch, or a ruling.

| Body | State | Unclassified survivors | Classified, awaiting review | In the 4b image |
|---|---|---:|---:|---|
| `rxiq_get_mis` | fixture-held | 0 | 4 | linked |
| `rfcal_txiq` | provisional | 0 | 0 | linked |
| `phy_get_i2c_data` | fixture-held | 1 | 0 | linked |
| `ram_phy_wakeup_init` | fixture-held | 1 | 5 | linked |
| `ram_wifi_get_tx_gain` | fixture-held | 2 | 1 | linked |
| `ram_check_noise_floor` | fixture-held | 3 | 12 | ROM-bound or not linked |

- `rxiq_get_mis`: No unclassified survivors. 4 classified survivors need review (2 were upheld in review 03 on the void basis), then a graded-source validation.
- `rfcal_txiq`: Every survivor is approved. It is provisional on the silicon question `unaligned` and needs a ruling, not a review.
- `phy_get_i2c_data`: 1 unclassified survivor, nothing pending.
- `ram_phy_wakeup_init`: 1 unclassified survivor, 5 classified ones to review.
- `ram_wifi_get_tx_gain`: 2 unclassified `extui 0,8 -> 0,9` mutants on arguments (class (b) candidates; a caller scan is drafted), 1 classified to review.
- `ram_check_noise_floor`: 3 unclassified survivors, 12 classified ones to review.

## Possible, not scheduled: 4 to 9 unclassified survivors (24)

These are parked for now. Each would need a fixture-gap search plus an argument batch. Take them up
only if a deployment app needs them, starting with the `linked` ones.

| Body | State | Unclassified survivors | Classified, awaiting review | In the 4b image |
|---|---|---:|---:|---|
| `phy_ftm_comp` | fixture-held | 4 | 0 | ROM-bound or not linked |
| `ram_wifi_tx_dig_gain` | fixture-held | 4 | 3 | linked |
| `rfpll_cap_track` | fixture-held | 4 | 1 | linked |
| `get_rf_freq_init` | fixture-held | 5 | 6 | linked |
| `get_tx_gain_value` | fixture-held | 5 | 0 | linked |
| `phy_2448m_spur_pwr` | fixture-held | 5 | 0 | linked |
| `ram_bt_get_tx_gain` | fixture-held | 5 | 0 | linked |
| `register_chipv7_phy_init_param` | fixture-held | 5 | 5 | linked |
| `rfpll_cap_init_cal` | fixture-held | 5 | 0 | linked |
| `tx_cap_init` | fixture-held | 5 | 1 | linked |
| `esp_recover_efuse_data` | fixture-held | 6 | 3 | ROM-bound or not linked |
| `pll_cap_mem_update` | fixture-held | 6 | 3 | linked |
| `ram_phy_i2c_init1` | fixture-held | 6 | 2 | linked |
| `ram_wifi_set_tx_gain` | fixture-held | 6 | 0 | linked |
| `rom_phy_freq_mem_backup` | fixture-held | 6 | 1 | ROM-bound or not linked |
| `set_adc_rand` | fixture-held | 6 | 8 | ROM-bound or not linked |
| `dig_gain_check` | fixture-held | 7 | 1 | linked |
| `phy_11p_set` | fixture-held | 7 | 2 | linked |
| `pocket_sar_power` | fixture-held | 7 | 1 | ROM-bound or not linked |
| `bb_init` | fixture-held | 9 | 2 | linked |
| `get_power_atten` | fixture-held | 9 | 2 | linked |
| `phy_cal_print` | fixture-held | 9 | 18 | ROM-bound or not linked |
| `phy_get_most_tpw` | fixture-held | 9 | 1 | linked |
| `ram_set_txcap_reg` | fixture-held | 9 | 3 | linked |

## Parked: 10 or more unclassified survivors (33)

Parked. The cost grows with the tail: a few of these have hundreds to over a thousand unclassified
mutants, many of them literal or data mutants of table constants. They stay retail.

| Body | State | Unclassified survivors | Classified, awaiting review | In the 4b image |
|---|---|---:|---:|---|
| `get_rfcal_rxiq_data` | fixture-held | 11 | 5 | linked |
| `txpwr_offset` | fixture-held | 11 | 4 | linked |
| `ram_iq_est_enable` | fixture-held | 12 | 4 | linked |
| `ram_set_chan_cal_interp` | fixture-held | 12 | 2 | linked |
| `set_rx_gain_param` | fixture-held | 13 | 0 | linked |
| `rfcal_txcap` | fixture-held | 14 | 0 | linked |
| `ram_temp_to_power` | fixture-held | 15 | 1 | linked |
| `rx_chan_dc_sort` | fixture-held | 15 | 2 | linked |
| `tx_pwctrl_init_cal` | fixture-held | 15 | 0 | linked |
| `register_chipv7_phy` | fixture-held | 16 | 0 | linked |
| `rxiq_cover_mg_mp` | fixture-held | 16 | 2 | linked |
| `ulp_code_track` | fixture-held | 16 | 2 | linked |
| `spur_coef_cfg_new` | fixture-held | 17 | 2 | linked |
| `txiq_cover` | fixture-held | 17 | 1 | linked |
| `phy_freq_correct` | fixture-held | 20 | 7 | linked |
| `phy_dig_ldo_cal` | fixture-held | 25 | 1 | ROM-bound or not linked |
| `bt_chan_pwr_interp` | fixture-held | 28 | 2 | linked |
| `set_rx_sense` | fixture-held | 28 | 12 | linked |
| `phy_txtone_start` | fixture-held | 30 | 3 | ROM-bound or not linked |
| `tx_gain_set` | fixture-held | 33 | 3 | linked |
| `freq_i2c_data_write` | fixture-held | 34 | 0 | linked |
| `pbus_rx_dco_cal` | fixture-held | 40 | 2 | linked |
| `phy_rfcal_data_check_value` | fixture-held | 44 | 13 | linked |
| `txdc_cal_v70` | fixture-held | 44 | 7 | linked |
| `rc_cal` | fixture-held | 64 | 3 | linked |
| `set_pbus_mem` | fixture-held | 71 | 4 | linked |
| `tsens_dac_cal_new` | fixture-held | 116 | 1 | ROM-bound or not linked |
| `set_rx_gain_table` | fixture-held | 120 | 4 | linked |
| `ram_tsens_temp_read_new` | fixture-held | 201 | 0 | ROM-bound or not linked |
| `set_rx_gain_cal_iq` | fixture-held | 212 (last grade) | 5 | linked |
| `rf_init` | fixture-held | 249 | 6 | linked |
| `rom_pbus_xpd_tx_on` | fixture-held | 647 | 3 | ROM-bound or not linked |
| `ram_get_chan_target_power` | fixture-held | 1308 | 5 | linked |

## Parked: no ledger entry (19)

The case search holds these fixtures back: unclassified mutants remain, and no source has been graded
under them. They stay retail.

| Body | In the 4b image |
|---|---|
| `correct_rfpll_offset` | linked |
| `freq_get_i2c_data` | linked |
| `freq_i2c_write_set` | linked |
| `gen_rx_gain_table` | linked |
| `pbus_rx_dco_cal_1step` | linked |
| `phy_analog_delay_cal` | ROM-bound or not linked |
| `phy_param_track_tot` | linked |
| `phy_set_rate` | ROM-bound or not linked |
| `ram_get_i2c_hostid` | linked |
| `ram_txpwr_cal_track` | linked |
| `rfcal_pwrctrl` | linked |
| `rfpll_cap_correct` | linked |
| `rfrx_sat_check` | ROM-bound or not linked |
| `rom_noise_check_loop` | ROM-bound or not linked |
| `rom_set_tx_gain_mem` | ROM-bound or not linked |
| `rom_txbbgain_to_index` | ROM-bound or not linked |
| `rxdc_est_min` | linked |
| `set_rx_gain_cal_dc` | linked |
| `wr_rx_gain_mem` | linked |

## Totals

| Group | Bodies | Linked in the 4b image |
|---|---:|---:|
| Next closes | 6 | 5 |
| Possible, not scheduled | 24 | 18 |
| Parked, 10 or more unclassified | 33 | 28 |
| Parked, no entry | 19 | 13 |
| **Total** | **82** | **64** |
