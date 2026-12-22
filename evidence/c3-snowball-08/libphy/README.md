<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 08: libphy.a (C3 reach lane)

These sections moved here from `evidence/c3-snowball-08/README.md` on 2026-12-19, unchanged, so that the
shared fixture README stops conflicting between lanes. Paths in them are relative to
`evidence/c3-snowball-08/`.

## libphy (D): three whole bodies back to strong (2026-12-18)

bias_dreg_i2c_set, rom_agc_reg_init and rx_agc_reg_opt live inside shared `.iram1` sections. Each
exemption entry was labelled "1 never executed; (x) N in another function of the same section".

A section-aware check (`libphy/stale-exemption-sites.txt`) found every listed site (7, 5 and 6) at or
beyond the body's `body_size` from the oracle receipt. Those sites are branches of other functions in
the section, which regress.py does not count toward the body:
- bias_dreg_i2c_set's only conditional branch (body 0x0) runs both ways;
- the other two bodies have no conditional branch.

A first check had conflated sections, whose addresses each restart at 0, and briefly seemed to place
an in-body branch at 0x52. The recorded check is the per-section one.

The entries stay, because the oracle skips those out-of-body sites through them; they are relabelled
"(x)"-only. The never-executed ratchet drops 1232 -> 1229. Regraded at 0793d266, all three are set
strong by ledger_sync.

## libphy: dispositions, A3 JTAG reach and E (2026-12-18)

Open libphy bodies after group D: 28 in groups A-E. Coordinator rulings of 2026-12-18 throughout.

Terminal dispositions (`libphy/dispositions.json`, 15 bodies):
- rig-gap (6): g_phyFuns bodies installed only on the rev0 ROM path (`phy_get_romfunc_addr` +0x44);
  the rig has no rev0 C3. Relocation search: `libphy/relocs.sh`, `relocs.out.txt`.
- rom-internal-only (2), cert-test-only (1).
- disabled-by-esp-idf (6 pll/rx-table tracking bodies): the gate flag (byte 0 of
  `sdk_cfg_priv_opts_extend`, r_plf_funcs slot 61) starts at 01, but ESP-IDF clears it in
  `esp_bt_controller_enable` before `btdm_controller_enable` posts message 9, the only message that
  puts the controller task in the state that reaches the gate. `libphy/pll-track-scan.py` checks
  every writer, poster and slot call in the 17 pinned archives and the ROM, with known positives.

A3, the four naked ROM-bound trampolines that C3_COVERAGE cannot instrument:
- JTAG hardware breakpoints on each trampoline and its C body (`tools/rom-override/README.md`), on the
  A3 coverage round's image: `rom_set_chan_reg` (from `chip_v7_set_chan_misc`), `rom_bt_filter_reg`
  and `rom_phy_ant_init` (from `rom_phy_reg_init`) reached. The markers equal the coverage round's.
  Round: `libphy/a3-jtag-20261219T054435`; receipts use the new `jtag` method.
- `rom_i2c_sar2_init_code` is the fallback for a zero ADC_SAR2_INITIAL_CODE. That register reads
  0x678 on warm boots and 0x000 after power-on; the cold-boot measurement is still pending.

E: `rom1_txpwr_cal_track` is ROM-bound only in `esp32c3.rom.eco7.ld`, so on this eco3 build it is
plain C, and its callers are override bodies. The A3 coverage round (`libphy/a3-cov-20261219T032531`,
C3-only marker baseline) reached it from `rom_wifi_track_tx_power` (itself from
`phy_param_track_tot`). The old blocked-rom-equiv record is superseded
(`libphy/dispositions-supersede-05.json`).

Promoted candidate -> whole by `tools/reach_receipts.py promote`: `rom_set_chan_reg`,
`rom_bt_filter_reg`, `rom_phy_ant_init` (jtag) and `rom1_txpwr_cal_track` (coverage). README recount:
libphy 188 whole / 105 candidate; C3 2,645 / 5,676. Grades and strength are unchanged.

## libphy C: calibration states, 5 bodies candidate -> whole (2026-12-18)

All five group-C bodies sit behind `register_chipv7_phy`'s stored-calibration and init-data gates.
Our images had turned calibration storage off (`sdkconfig.defaults`), which is why none had been
reached; ESP-IDF's default is on, and the coordinator ruled the states an app can produce in domain.
Rounds on one C3 (no AP, channel 1, 10 dBm cap), whole flash saved first and restored with an equal
read-back hash (which also removes the stored calibration and our NVS marker):
- `phyc-c1-boot1`: `C3_PHY_CAL` + `C3_PHY_CAL_ERASE` (CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE=y,
  CONFIG_ESP_PHY_CALIBRATION_MODE=0, `esp_phy_erase_cal_data_in_nvs()` once): ESP-IDF logs the failed
  load, calibrates fully and stores.
- `phyc-c1-boot2`: stored data, mode PARTIAL: `phy_rfcal_data_check_value` (from
  `register_chipv7_phy`), `rf_cal_data_recovery` and `get_iq_value` (from `phy_rfcal_data_check_value`).
- `phyc-c3-boot1`: plus CONFIG_ESP_PHY_INIT_DATA_IN_PARTITION=y with developer-supplied init data that
  differs from ESP-IDF's only in params[75] = 1 (`libphy/phy-init-custom.py`; offset bytes 73-74 stay
  0): `chip_v7_set_chan_offset` (from `register_chipv7_phy`) and `phy_freq_correct`.
The markers match the C3-only baseline. Every scan result was on channel 1; raw scan lines were
dropped from the local logs before anything was kept. README recount: libphy 193 whole / 100 candidate;
C3 2,650 / 5,671.

## libphy stub audit (wave43/wave44): no change, one stand-in replaced by a model (2026-12-19)

The same method, applied to libphy's 293 bodies (`libphy-stubs/`). The per-call-site check (`a0use.py`)
reads a disassembly that is not tracked. Regenerate it with
`riscv32-esp-elf-objdump -dr --no-show-raw-insn` on the pinned `esp_phy/lib/esp32c3/libphy.a`.
- **Result use:** 129 of 409 direct call pairs ignore the callee's result. `stub_retsets.py` gives
  exact sets for 6 stubbed callees whose result some caller reads (`retsets.json`). The rest are
  open (a load, entry or indirect marker). `start_tx_tone_step` is left out: its constant result is a
  register mask, and no caller reads it.
- **Impossible results:** 10 bodies consumed out-of-set results (`dependence-returns.json`), most of
  them `phy_get_rf_cal_version` (always 0x4d3) and `wait_freq_set_busy`. The credited arms of all 10
  are still reached by in-set cases. `register_chipv7_phy` was the widest: 51 of its 89 cases, and
  18 arms flagged before the in-set twins were counted.
- **Labels and twins:** `phy_stub_returns.STUB_RETURNS`, with callers from the retail relocations
  (`phy_stub_callers.json`). `targets._phy_stub_domain` labels the out-of-set cases beyond domain and
  adds in-domain twins. It leaves out bodies whose stubs are sequence models.
- **Out-parameters:** 8 stubbed callees store through an argument (`outparam-spec.json`, read from
  the retail stores). Their 13 callers were graded with every buffer filled with 0x00, 0xff and random
  bytes (`stuboutfill.py`). Credit changed in one place only (`dependence-outparams.json`):
  `txtone_linear_pwr`'s branch at 0x30, which tests `get_sar_sig_ref`'s second output.
  - The stub wrote neither output, so the branch read uninitialised stack. The harness fills the
    stack with the case index, so that value depended on the case number.
  - The retail callee always writes both outputs: `*sig = u - t`, or 0 when `u < t`, from
    `phy_param` halfwords 218 and 220. 26 of the 40 cases left a pair the callee cannot produce
    (`sar-sig-ref-before-model.json`, from `sarref.py`).
  - **Fix:** `wave43_callbacks.sar_sig_ref_model` computes both outputs as retail does, from two
    halfwords the case picks through the void stub's unused result word. Both arms now come from
    real outputs (0x32 in 26 cases, 0x36 in 14).
- **Regrade:** all 293 bodies equal the ledger, with the labels and the model. The 293 receipts are
  re-recorded at the oracle commit. **No lowerings, no change.**

## libphy sweep: partial bodies' one-way sites (phy-sweep, 2026-12-22)

All 33 one-way sites of the 15 libphy.a bodies that were `partial` at main 34bc2a2d are classified in
[`sweep/`](sweep/README.md) (`sweep/census.json`): 3 closed by in-domain cases (`register_chipv7_phy`
0xa2, modelling review 65's race on phy_param+229; `ram2_rfpll_cap_correct` 0xc6/0xd4) and 30 approved
(29 constant-argument sites, review 84; `set_rx_gain_cal_iq` 0x23e, review 65). All 15 entries are now
strong, and no libphy.a entry is partial.

## Family audit of constant g_phyFuns results (phy-clamp, 2026-12-22)

Review 84 asked for the family audit of slot 40 (ROM clamp). [`clamp/`](clamp/README.md): slots 40, 256
and 272 and `get_iq_value` are computed from their arguments and slots 428, 440, 464 and 336 return only
values their ROM routine can, for every wave43/wave44 target (and slot 40 for libbtbb's wave46). Many
arms had been reached only by cases with impossible results; under the models all are reached again
(three needed new in-domain hook cases). Regrade 328/328 with identical branch coverage; no ledger change.
