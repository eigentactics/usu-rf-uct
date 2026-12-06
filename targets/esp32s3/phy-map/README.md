<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# S3 retail libphy / libcoexist mapped onto our C3 C

`phy_map.py` compares every function in the ESP32-S3 retail `libphy.a` and `libcoexist.a`
(Xtensa LX7, ESP-IDF v6.1.1) with its ESP32-C3 counterpart (RV32IMC, the pinned archives in
`sdk/c3-radio-archives.sha256`). Every C3 function in both archives already has a
reconstruction (`ledger/esp32c3.json`, `source` field), so a match says how much of the
S3 archive is "port our C3 C" and how much is new. `phy_map.json` holds the per-symbol result.

```sh
python3 -I targets/esp32s3/phy-map/phy_map.py            # <1 s, writes phy_map.json
python3 -I targets/esp32s3/phy-map/phy_map.py --idf ~/esp/esp-idf --out /tmp/x.json
```

It needs only the ESP-IDF toolchains under `~/.espressif/tools` (the two objdumps) and Python 3;
it reads ELF/ar itself (symbols, sections, literal pools, relocations). It checks the C3 archive
hashes against the pinned list and records the S3 hashes in the JSON. Output is deterministic.

## Method

For each function, a fingerprint:

| Item | Xtensa (S3) | RISC-V (C3) |
|---|---|---|
| ordered direct callees | `call*`, `l32r`+`callx*` via `R_XTENSA_ASM_EXPAND` | `R_RISCV_CALL[_PLT]`, `jal`/`j` to a global |
| constant call arguments | `a10..a13` (call8) tracked through `movi`/`l32r`/`addi` | `a0..a3` tracked through `li`/`lui`/`addi` |
| named refs and strings | literal relocations (`R_XTENSA_32`, addend partly in place) | `HI20`/`LO12`, local anchors `.LANCHORn` resolved to the named symbol |
| symbol fields | `sym+off` loads/stores and one deref `sym+off->disp`, word-granular, read or write | same |
| MMIO | effective load/store addresses and constants in `0x60000000..0x600fffff` | same |
| wide constants | values outside the 12-bit immediate range of both ISAs (not addresses) | same |
| branches | conditional branches + conditional moves/min/max + `loop*` | conditional branches |

Materialized values (`lui`, `l32r`, ...) count only if used as values: one consumed as an address
base or by an `addi` is replaced by the result, so a 4K-aligned `lui` base never counts as a
constant. Division-by-constant magic (`mulsh`/`mulh` inputs) is dropped. Names are compared after
mapping chip-specific ROM-patch prefixes (`ram1_`/`rom1_`/`rom2_X` on C3 = `ram_`/`rom_X` on S3)
and pairing S3-only with C3-only names that differ only in that prefix (36 pairs) or a version
suffix `_new`/`1` (9 pairs, e.g. `ram_tsens_temp_read_new` = `tsens_temp_read1`). Paired C3 names
are in each entry's `c3_name`.

Classes: `equivalent` (everything matches, branch counts within 20%), `equivalent_mod_mmio`,
`equivalent_trivial` (both fingerprints empty), `differs_weak` (only weak differences: mask-like
or off-by-one constants, which are typically shift-pair vs mask or `<` vs `<=` codegen; branch
counts; `g_phyFuns` ROM-table slot offsets), `differs` (a strong difference: callees, call order,
call arguments, refs or strings, symbol fields, other constants), `s3_only`, `c3_only`.

### Checks on the method

- **Shuffled-pair control.** Each S3 function judged equivalent is compared with a *different* C3
  function (the next equivalent name). libphy: 0 of 104 shuffled pairs come out `equivalent`, 7
  come out `equivalent_mod_mmio` (single-register getters such as `phy_get_cca` vs
  `phy_get_fetx_delay`, which differ only in the register address). libcoexist: 1 of 69
  (`coex_core_pti_get` against `coex_core_pti_set`). Recording read vs write on field accesses
  removed a second coexist false match (`coex_schm_interval_get`/`_set`). So `equivalent` discriminates well; a bare
  MMIO-only match does not, which is why MMIO differences are never counted as equivalent.
- **Hand checks.** `pwdet_code_cal`: S3 `movi.n a10, 80; callx8 pwdet_ref_code`, C3 `li a0,120;
  call pwdet_ref_code` (reported as a `call_args` difference). `start_tx_tone_step` (equivalent):
  identical MMIO set `0x60006000/40/44/50/1e4` and constants on both chips.
- Three extractor bugs were found by these checks while building the tool and are fixed: C3 local
  anchors (`.LANCHOR0+off`) were not resolved to `coex_schm_env` etc.; RISC-V branches carrying
  `R_RISCV_BRANCH` were not counted; Xtensa string literals resolved to offset 0 because
  `R_XTENSA_32` keeps part of the addend in the literal word.

### Limits (read before relying on a class)

- This is **structural correspondence across two ISAs and two compilations, not equivalence.**
  Arithmetic, bit positions inside masks, small immediates (|v| <= 2047), loop bounds, and
  anything computed in registers are not compared. Two functions with the same callees, refs and
  constants can still compute different values.
- Register tracking is linear (no control-flow merge), so call arguments and MMIO addresses
  reached through loops or indexing are missed (`freq_i2c_write_set` shows 24 unrolled MMIO
  addresses on S3 and one base on C3). Unknown arguments (`?`) are not compared.
- Field offsets are word-granular and one dereference deep. Pointer arguments are not followed.
- `g_phyFuns` is filled at run time (S3 ROM defaults plus `ram_*` overrides), so table slots are
  not decoded to function names; slot differences are reported as `rom_table` and counted weak.
- Inlining differs between the two builds (C3-only `coex_core_lock`, `bias_dreg_i2c_set` and
  `rfrx_sat_rst.part.1` are out-of-line helpers whose S3 counterparts may be inlined), which shows
  up as callee differences.

## Counts

S3 bytes are the Xtensa function sizes (S3 libphy 41,910 B in 289 functions; C3 libphy 49,784 B
in 293).

| libphy.a | functions | S3 bytes | share |
|---|---:|---:|---:|
| equivalent | 85 | 6,247 | 14.9% |
| equivalent_trivial | 19 | 551 | 1.3% |
| equivalent_mod_mmio | 0 | 0 | 0% |
| differs_weak | 70 | 13,116 | 31.3% |
| differs | 94 | 19,511 | 46.6% |
| s3_only | 21 | 2,485 | 5.9% |
| c3_only | 25 | (C3 4,290) | |

`differs_weak` splits into 46 `rom_table` only, 16 mask/off-by-one constants only, 5 both, 3 branch
count. Of the 94 `differs`, 20 differ only in symbol fields, and 6 of those are fully explained
by the `phy_param` shift below.

| libcoexist.a | functions | S3 bytes | share |
|---|---:|---:|---:|
| equivalent | 57 | 1,971 | 49.2% |
| equivalent_trivial | 12 | 152 | 3.8% |
| differs_weak | 7 | 518 | 12.9% |
| differs | 14 | 1,331 | 33.2% |
| s3_only | 1 (`esp_coex_external_set_txline`) | 32 | 0.8% |
| c3_only | 6 (`coex_core_lock`, `coex_core_unlock.isra.0`, `coex_schm_change_phase`, `coex_schm_is_loop_allowed`, `coex_schm_status_change`, `coex_schm_timeout_process`) | (C3 2,420) | |

The coexist `differs` are mostly the C3 out-of-line lock/scheduler helpers above (callers differ
in callees: `coex_core_enable`/`disable`, `coex_schm_status_bit_set`/`clear`, ...), plus
`esp_coex_status_bit_set`/`clear` (different constant arguments and constants).

## Systematic differences

1. **`phy_param` layout.** The tail of the PHY parameter block sits 0x78 bytes later on C3: S3
   `phy_param+0x2a0, 0x2a4, 0x2a8, ..., 0x2c0` = C3 `+0x318, 0x31c, 0x320, ..., 0x338` (seen in
   `i2c_bbpll_set`, `phy_bbpll_en_usb`, `ram_set_pbus_reg`, `save_pbus_reg`,
   `set_chan_freq_sw_start`, `phy_param_set`, `ram_phy_wakeup_init`, `ram_fe_i2c_reg_renew`, ...).
   Lower fields do not shift uniformly (e.g. `phy_cal_print` reads S3 `+0x248/+0x26c/+0x290`
   against C3 `+0x170/+0x178/+0x210`). A C3-to-S3 field map is needed before porting.
2. **ROM dispatch.** 107 libphy functions differ in `g_phyFuns` slots. S3 calls more PHY ROM
   routines through the table (e.g. `bb_init`, `bt_tx_gain_init`, `chip_v7_set_chan_misc`) where C3
   calls `rom1_*`/`ram1_*` directly, and the slot layout is chip-specific (`g_phyFuns_instance` at
   S3 `0x3fcef3d8`, C3 `0x3fcdf300`).
3. **Temperature sensor registers.** S3 drives TSENS through `0x60008850` (2-bit field
   `0xc00000`), C3 through `0x60040058` (1-bit `0x400000`): `phy_set_tsens_power`,
   `ram_tsens_code_read`, `rom_phy_xpd_tsens`, `tsens_read_init_new` (S3 `0x60008034/850/904` vs C3
   `0x6004005c`, `0x600c0014/1c`).

## Key differences for power work

| # | Function (S3 / C3 name) | Area | What differs |
|---|---|---|---|
| 1 | `ram_phy_wakeup_init` / `ram1_phy_wakeup_init` | wake-up | Different sequence. S3: `bias_reg_set`, `phy_freq_module_resetn`, `phy_set_tsens_power`, `rx_11b_opt`, `wait_freq_set_busy`, `phy_i2c_bbtop_wakeup`, `phy_wifi_enable_set`. C3: `phy_bbpll_cal`, `bias_dreg_i2c_set`, `tsens_read_init1`, `fe_i2c_reg_renew`, `wifi/bt_tx_dig_gain`, `phy_i2c_init1`, `phy_reg_init`, `set_chan_reg`. S3 wakes the analog top through I2C (`phy_i2c_bbtop_wakeup`) instead of re-initializing; 16 S3-only vs 9 C3-only `g_phyFuns` slots. |
| 2 | `phy_close_rf` | close_rf | C3 reads the temperature (`tsens_temp_read`) and `phy_param+0x318/0x31c` before closing; S3 only calls `ram_phy_close_rf`. |
| 3 | `ram_phy_close_rf` / `ram1_phy_close_rf` | close_rf | S3 calls `bias_reg_set` (reads `phy_param+0x2a0`); C3 calls `bias_dreg_i2c_set` and `phy_bbpll_cal`. 5 vs 3 differing `g_phyFuns` slots. |
| 4 | `phy_wakeup_init`, `phy_i2c_bbtop_wakeup` | wake-up | Same callees (modulo `ram_`/`ram1_`); differ only in ROM-table slots. Direct port. |
| 5 | `ram_chip_i2c_readReg` / `writeReg`, `ram_i2c_master_reset` (C3 `rom1_*`) | I2C analog | Same structure (critical section around the master); slot offsets and one mask constant differ. Direct port with S3 slots. |
| 6 | `ram_phy_i2c_init1` / `rom1_phy_i2c_init1` | I2C analog init | S3 `memset`s two tables; C3 calls `i2c_sar2_init_code` and stores constant init bytes (`0x62626262`, `0x6b6b6b6b`, `0x04030201`, ...). The S3 analog init values come from elsewhere; needs S3 work. |
| 7 | `ram_fe_i2c_reg_renew` / `ram1_fe_i2c_reg_renew` | I2C front end | S3 also calls `btbb_wifi_bb_cfg2` (libbtbb); constants `0x5000` vs `0x1e1e0000`. |
| 8 | `phy_xpd_tsens` | TSENS power | S3 passes `phy_param+0x2a2` to `phy_set_tsens_power`; C3 passes 0. |
| 9 | `phy_set_tsens_power`, `ram_tsens_code_read`, `tsens_read_init_new` | TSENS | Different peripheral registers (systematic difference 3). |
| 10 | `ram_tx_pwctrl_background` | TX power control | S3 (82 B) runs `rfpll_cap_track` and reads `phy_param+0x98/0x9c/0x2a0` and uses 5 `g_phyFuns` slots; C3 (12 B) tail-calls `phy_param_track_tot`. |
| 11 | `ram_txpwr_cal_track` / `rom1_txpwr_cal_track` | TX power vs temperature | C3 also runs `phy_bbpll_cal` twice and reapplies `bt_set_tx_gain`/`wifi_set_tx_gain`; S3 only `temp_to_power` and a log line with an extra field. |
| 12 | `pwdet_code_cal` | PA power detector | Reference code argument 80 (S3) vs 120 (C3). |
| 13 | `rx_agc_reg_opt`, `rom_agc_reg_init` | AGC | AGC register setup moved: S3 `rx_agc_reg_opt` writes `0x6001c134` with `0xa60`; C3 does that in `rom_agc_reg_init`, and its `rx_agc_reg_opt` writes `0x6001c034/094/0a4/13c` and reads `phy_param+0x1f4`. |
| 14 | `rc_cal` | RC calibration | Different floating-point constants (S3 `0x4068b333…`, `0x40704000` = 260.0) and C3 reads the `wifi_ht20`/`wifi_ht40` tables. |
| 15 | `i2c_bbpll_set`, `phy_bbpll_en_usb` | BBPLL | Same code; only the `phy_param` shift. |
| 16 | `phy_dig_ldo_cal`, `rom_phy_xpd_rf`, `rom_pbus_xpd_tx_on` | LDO / RF power-up | Same callees and constants; ROM-table slots only. |
| 17 | C3-only `pa_i2c_track`, `rom1_tx_paon_set`, `tx_ict_stg0_cal`, `phy_current_level_set`, `ram_pkdet_vol_start` | PA | C3 PA tracking and current-level control with no S3 function of that name. |
| 18 | S3-only `phy_analog_delay_cal`, `phy_internal_delay`, `phy_set_tsens_range`, `pwr_limit_force`, `phy_wftx_ref_set`, `tx_gain_set`, `ram_wifi_tx_dig_gain_reg` | cal / TX power | S3 functions with no C3 counterpart. |

## Estimate: port vs new for S3 libphy

By S3 bytes (functions):

- **Recompile the C3 C** (`equivalent` + `equivalent_trivial`): ~16% (104).
- **C3 C with mechanical edits** (`differs_weak`: S3 `g_phyFuns` slots, mask constants): ~31% (70).
- **C3 C as the starting point, function-level edits** (`differs`: callees, `phy_param`
  offsets, constants, call arguments): ~47% (94). A `phy_param` field map covers part of this.
- **New** (`s3_only`): ~6% (21 functions, 2.5 KB).

So roughly half of S3 libphy is a port of our C3 C with mechanical changes, about 45% starts from
the C3 C but needs real per-function S3 work, and about 6% is new. libcoexist is closer: 55% of
bytes match outright, 13% weak, 33% differ (largely the C3 out-of-line lock/scheduler helpers),
and one 32-byte function is new.

Verification is the larger cost: the project's oracle runs retail RV32 in Unicorn, which has no
Xtensa target. An S3 libphy reconstruction needs an Xtensa LX7 oracle (for example Espressif's
QEMU fork) before any of these classes can be graded the way the C3 bodies were.
