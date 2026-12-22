<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libphy: family audit of constant g_phyFuns results (phy-clamp, 2026-12-22)

**Question (review 84).** g_phyFuns slot 40 is ROM `rom_get_data_sat`, a clamp: high above high, low
below low, else the value. phy-sweep modelled it for `ram2_rfpll_cap_correct` only
(`wave43_callbacks.CLAMP_MODEL_TARGETS`). The other libphy case generators gave slot 40 a constant
the real callee cannot return for the arguments it is passed. Which bodies are affected, did any
witness of a two-way site (or any strong body) rely on such a result, and do other g_phyFuns slots in
the same fixtures (wave43, wave44 and libbtbb's wave46) have the same problem?

**Answer.** Every reader of slot 40 and slot 256 (ROM `rom_abs_temp`) had impossible results in most
of its cases, and many arms were reached at the base tree only by cases carrying one. Slots 40, 256
and 272 and libphy `get_iq_value` are now computed from their arguments, and slots 428, 440, 464 and
336 return only values their ROM routine can. All models apply to every target, after the
`phy_hooks` entries. Three arms were left with no possible witness, and each got an in-domain hook
case. After that the regrade of all 328 libphy.a and libbtbb.a bodies gives the same branch
coverage as before, body by body. **No body loses a two-way site, no ledger key changes, and no
exception is needed.**

## Census

- **Static.** [physlots.py](physlots.py) is a flow-insensitive per-function census of g_phyFuns slot
  loads over the pinned archives. It is anchor- and addend-aware: inside `phy_init.o` the table is
  reached through `.LANCHOR0`, the start of `.bss.g_phyFuns`, and through a saved register holding
  its address. The first version missed both, and the known positive, `phy_rfcal_data_check_value`
  reading slot 256, is now found.
  - Every "any" hit with an untracked base was checked by hand: each is a 0x60006110 MMIO load,
    not a table read.
  - No function passes the table pointer on.
  - Output: [physlots-libphy.out.txt](physlots-libphy.out.txt) and
    [physlots-libbtbb.out.txt](physlots-libbtbb.out.txt).

  | Slot (ROM routine, rev3 `g_phyFuns_instance`) | Bodies reading it |
  |---|---|
  | 40 `rom_get_data_sat` | 12 libphy (`get_power_atten`, `get_rf_freq_init`, `pbus_rx_dco_cal_1step_new`, `phy_get_rx_gain`, `phy_rx_band_set`, `phy_rx_gain_check`, `phy_txtone_start`, `ram2_rfpll_cap_correct`, `rom1_bt_get_tx_gain_new`, `rom1_txpwr_cal_track`, `rom2_ulp_code_track`, `tx_pwctrl_init_cal`); 1 libbtbb (`bt_bb_get_tx_pwr_table`) |
  | 256 `rom_abs_temp` | 10 libphy (`get_rfcal_rxiq_data`, `pbus_rx_dco_cal`, `pbus_rx_dco_cal_1step_new`, `phy_rfcal_data_check_value`, `phy_rx_gain_check`, `ram2_rfpll_cap_track`, `rfcal_track`, `rom1_txpwr_cal_track`, `rx_chan_dc_sort`, `txiq_cover`) |

  `rfcal_txcap`, named in the phy-sweep README, reads no slot (it calls `get_power_atten`, a stub
  there).

- **Dynamic.** [tools/instr.py](tools/instr.py) patches a copy of the tree to log every slot-40,
  slot-256 and `get_iq_value` call with its final result and what the ROM or libphy routine returns
  for the call's arguments. The same bodies appear as in the static census.
- **ROM semantics.**
  - The rev0, rev3 and rev101 tables hold `rom_get_data_sat` at word 10, `rom_abs_temp` at word 64
    and `rom_set_chan_cal_interp` at word 68.
  - Each routine has the same instruction sequence in all three revisions.
  - `phy_get_romfunc_addr` stores into none of slots 40, 256, 272, 336, 428, 440 or 464.
  - Slots 428 and 336 reach libphy code through slots it does patch: 400 (`rom1_chip_i2c_readReg`)
    and 332 (`rom1_read_sar2_code`). Their ranges come from those routines.

## Impossible results at the base tree (455f0df5)

Counts are cases of the grade (all cases, labelled ones included) with at least one call whose result
differs from the real routine's.

| Callee | Body: cases with an impossible result / cases calling it |
|---|---|
| slot 40 | `get_power_atten` 271/275, `get_rf_freq_init` 24/32, `pbus_rx_dco_cal_1step_new` 161/161, `phy_get_rx_gain` 40/40, `phy_rx_band_set` 34/34, `phy_rx_gain_check` 52/58, `phy_txtone_start` 40/40, `rom1_bt_get_tx_gain_new` 42/43, `rom1_txpwr_cal_track` 66/67, `rom2_ulp_code_track` 36/40, `tx_pwctrl_init_cal` 89/89, `ram2_rfpll_cap_correct` 0/187 (already modelled) |
| slot 256 | `get_rfcal_rxiq_data` 72/132, `pbus_rx_dco_cal_1step_new` 442/561, `phy_rfcal_data_check_value` 74/80, `ram2_rfpll_cap_track` 38/42, `rfcal_track` 36/40, `rom1_txpwr_cal_track` 66/67, `txiq_cover` 36/50; 0 in the three previously modelled bodies |
| `get_iq_value` (out-parameter) | `phy_rfcal_data_check_value` 80/80 |
| slots 428, 464, 336 | results outside the ROM range (above 0xff, 0x1ff and 0xffff) in at least 13 of 14, 8 of 9 and 3 of 3 reading bodies |

**Witnesses** ([witness.json](witness.json), [tools/witness.py](tools/witness.py)).
- For every two-way arm of these bodies, the json lists its in-domain witnesses at the base tree and
  whether all of them carried an impossible result.
- Such arms exist in 13 bodies (111 arms; `get_power_atten` 5, `rom1_txpwr_cal_track` 18,
  `ram2_rfpll_cap_track` 7, `pbus_rx_dco_cal_1step_new` 9, `phy_rfcal_data_check_value` 41,
  `phy_cal_print` 14, ...). The count over-approximates: a witness counts as impossible when any
  call in its case was.
- Under the models every one of those arms is reached again, by consistent cases, and no arm is lost
  (`arms_lost_under_model` is empty for every body).

## Other slots: per-slot perturbation scan

[perturbation-scan.json](perturbation-scan.json) ([tools/perturb.py](tools/perturb.py),
[tools/cmp.py](tools/cmp.py)) covers the 74 slots the wave43/wave44 cases call, except slots 40 and
256. Each slot's result was forced to 0, and then to 1, in the bodies that call it.
- For 69 slots no body's coverage changes, so no witness depends on what those slots return. Their
  constants (often outside the routine's range) affect only call records and stored values.
  - This covers the pure ROM helpers: 52/56 `bt_index_to_bb`/`bt_bb_to_index`, 104 `mhz2ieee`,
    164 `phy_byte_to_word`, 236/240 the txbbgain/index pair, 280 `linear_to_db`, 288
    `get_target_power_offset`, 376/380 the i2c masks, 504 `chan_to_freq` and 536 `code_to_temp`.
  - In `rom_set_tx_gain_mem` the 56/236 result is only a table index (0..3 in its cases). Large
    constants fault there; no branch depends on the result.
  - These slots are listed, not modelled.
- Five slots drive branches, and each is now modelled (`wave43_callbacks.slot_result_model`, also
  used by wave44):

| Slot | ROM result | Model |
|---|---|---|
| 272 `rom_set_chan_cal_interp` | interpolation over three signed bytes at a0 for channel a1, a sign-extended byte | computed exactly (`chan_cal_interp`) |
| 428 i2c read | a register byte (via `rom1_chip_i2c_readReg` and `rom_chip_i2c_readReg_org`) | value & 0xff |
| 440 i2c read mask | (byte >> lsb) & field mask, zero-extended | value & field mask & (0xff >> lsb) |
| 464 `rom_pbus_rd` | a 9-bit field | value & 0x1ff |
| 336 `rom_get_sar2_vol` | slot 332's result, `rom1_read_sar2_code`'s halfword | value & 0xffff |

Under these models the regrade differs only in `rom1_wifi_get_tx_gain` 0xc4. There, power - interp
fell below -80 only when interp was a constant beyond a byte. In-range values leave every case
unchanged.

## The three arms that needed cases

| Body, site | Why only impossible results reached it | Case (oracle/rv32/phy_hook_cases/) |
|---|---|---|
| `phy_rfcal_data_check_value` 0x2be | the decode pair after the IQ loops differed by more than 4 only under a constant abs | 4 cases (and their twins) whose record and phy_param words decode, through `get_iq_value`, to I values differing by 22, 31, 0 and 5 |
| `pbus_rx_dco_cal_1step_new` 0x164, 0x190 | dual path: a first record above 49 in I (Q) with the I (Q) difference under the threshold | 2 record sequences x 6 (mode, path) |
| `rom1_wifi_get_tx_gain` 0xc4 | power - interp < -80 with interp a byte | 3 cases: calibration bytes 20, entry powers from -96 up, around the -80 and +24 edges (new module) |

## Regrade and ledger

- **Regrade.** `tools/regress.py` over the 293 libphy.a and 35 libbtbb.a keys, at
  455f0df5 (base) and at 34c75ce5 (models and cases). Both runs pass 328/328.
- **Coverage.** Two-way sites, labelled sets and beyond-domain sites are equal for every body.
  Case counts change only for `pbus_rx_dco_cal_1step_new` (561 → 573), `phy_rfcal_data_check_value`
  (144 → 156) and `rom1_wifi_get_tx_gain` (41 → 44).
- **Receipts.** `tools/grade_reproduce.py` re-records the 328 receipts at 34c75ce5 (328 reproduced,
  none lowered).
- **Ledger.** `tools/ledger_sync.py --without-evidence` has nothing to apply. **No ledger key
  changes.**
- **Controls.** [tools/test_phy_slot_models.py](../../../../tools/test_phy_slot_models.py) runs
  through uv with the pinned unicorn. With a model disabled, the review-84 constant (0xfff0 for a cap
  in [0, 511]) goes through, and the test catches it.

## Not done here

- **Named-callee out-parameters.** Values written through named libphy stubs (for example
  `rxdc_est_min_new`'s records and `rom2_get_tx_gain_value1`'s power) are hand-chosen within the
  ranges their hook modules state. `get_iq_value` is the only one modelled here, because it is a
  pure decode.
- **Non-default archives.** The `librftest.a` (wave52) and `libbttestmode.a` (wave53) fixtures,
  CONFIG_ESP_PHY_ENABLE_CERT_TEST (default n), are unchanged.
- **Searched pools.** Generated pools are not in git and were not regenerated. The models apply to
  their cases at grading, and the regrade above includes them.

## Commands

    L=$IDF_PATH/components/esp_phy/lib/esp32c3/libphy.a; B=${L%/libphy.a}/libbtbb.a
    riscv32-esp-elf-objdump -dr $L > phy.dis; riscv32-esp-elf-readelf -sW $L > phy.syms
    python3 -I physlots.py phy.dis phy.syms 40 256 272 336 428 440 464     # and libbtbb.a likewise
    # build host, nice 15, ulimit -v 12 GB; trees = copies with the libphy pools and generated tables
    python3 tools/instr.py COPY      # diagnostic logging (PHYCLAMP_LOG=...), never in the checkout
    python3 -B tools/regress.py --keys KEYS -j 8 --report R.json --receipts RC --case-edges CE
    python3 tools/witness.py LOG CE_BASE CE_MODEL RC_MODEL witness.json
    python3 tools/perturb.py COPY    # then PHYSLOT_PERTURB=phyfun_slot_N=0 (and =1) regress.py per slot
    python3 tools/cmp.py RC_BEFORE RC_AFTER
    python3 -B tools/grade_reproduce.py R.json --raw-receipts RC --commit 34c75ce5... --out S.json --date 2026-12-22 --write
    python3 -B tools/ledger_sync.py --without-evidence R.json      # nothing to apply
