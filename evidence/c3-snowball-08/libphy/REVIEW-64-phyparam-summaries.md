<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
<!-- Copy of the independent review's verdict (review 64, ~/scratch/review-64/VERDICT.md), with
quoted instructions paraphrased so no disassembly is tracked. Changes C1-C6 are applied in the
commit that adds this file; see PROOF-phyparam-summaries.md, "Review 64". Paths under
~/scratch/review-64/ are the reviewer's private workspace and are not published. -->
# Review 64: PROOF-phyparam-summaries (branch claude/phy-summaries, f6cbbc78)

**Verdict: APPROVE-WITH-CHANGES.**

The conclusion holds. In the domain, no code writes phy_param byte 230 or 239. That makes
`chan14_mic_cfg` no-c3-caller and `phy_11p_set` cert-test-only. I reproduced both revision
runs exactly, and five independent variants of the tool give the same verdict. Four modelling
gaps in the tool are not stated as premises. Each one turned out not to matter (checked below),
but the proof and tool should record them before merge (changes C1-C4). C5 and C6 are wording.

Inputs: the pinned libphy.a (65d359…), libbtbb.a (35cc74…), librftest.a and libbttestmode.a
match `sdk/c3-radio-archives.sha256`. I used ESP-IDF v6.1.1 and the esp-rom-elfs 20260528
rev3/rev101 ELFs. All work is in `~/scratch/review-64/`; the repo was only read.

## Reproduction
`phyparam_summaries.py` was rerun with the README command. `s3.json` and `s101.json` are
byte-identical to the committed `.json` files. The site counts match: 117/3/0 for rev3 and
123/3/0 for rev101, with prior coverage at 126 and 133 rows and none missing. `check_summaries.sh`
passes all 11 checks.

## 1. Table and channel words
- **ROM image.** I extracted `.data_phyrom` by file offset (the section is W, not A). It has 175
  words in both revisions. The last word, `rom_phyFuns`, holds `g_phyFuns_instance`
  (0x3fcdf300 in rev3, 0x3fcdf35c in rev101). Every one of the 174 slots is a ROM function
  symbol. Spot checks of 28 slots match the tool's site targets.
- **Overrides.** I read `phy_get_romfunc_addr` by hand. The version==0 arm installs 11 slots,
  the version!=0 arm installs 5, and both arms fall into a common block of 23. That gives 39
  distinct slots, the same set and targets as the tool lists.
- **No other writer.** I wrote my own ROM constant-address scan and a ROM scan for
  "load T, then store through T, ALU on T, or store T" (`tools/romconst.py` plus an inline
  scan). The only ROM write to the table, `rom_phyFuns` or `phy_param_rom` is
  `rom_phy_param_addr`'s store to `phy_param_rom` (0x4003ac6a in rev3, 0x4003dbf4 in rev101).
  Two other hits from my flow-insensitive scan are false positives on other paths:
  - rev3 a byte store is a write to phy_param+507;
  - rev101 a word store has a5 = 0x6000e000 on that path.
- **Readers of `phy_param_rom`.** 12 functions read it in rev3 and 17 in rev101.
- **RAM side.**
  - `phy_init.o` has exactly one `LO12_S .LANCHOR0` (`g_phyFuns`), at `phy_get_romfunc_addr`+0x1c.
  - Across all 17 pinned archives, nothing outside libphy, libbtbb, librftest and
    libbttestmode names `g_phyFuns` or `phy_param`.
  - A RAM scan for stores through T finds only `phy_get_romfunc_addr`'s 39 stores. My linear
    scan sees 34 of them; the other 5 sit in the `.L14` block and are visible in the listing.
  - ESP-IDF C never names `phy_param`, `g_phyFuns` or `phy_param_rom`.
- **Other ROM data.** The only `.rodata` words pointing at the table are inside
  `ets_rom_layout`, which is a layout descriptor. Its readers are not writers.
- **gp/tp.** ROM code uses gp/tp only for exception-frame save and restore.

## 2. Call-site sample (24 rows, re-derived by hand from disassembly)
In every row I confirmed the slot content myself and read each callee for stores through the
P registers, P stored anywhere, and P passed on.
- **RAM roots.**
  - `rom_set_chan_reg` 0xca: `rom_set_rx_comp` only reads a1/a2; its stores are MMIO.
  - `rom_set_chan_reg` 0xfe: libphy `rom_set_txcap_reg` only reads a0 and writes its own
    frame; its calls carry no P.
  - `set_chan_freq_sw_start` 0x2c: `correct_rfpll_offset` does a halfword store through a2, so it writes 226..227.
  - `ram1_phy_wakeup_init` 0x1f4: `rom_tx_pwctrl_bg_init` → slot 252 `rom_en_pwdet` → tail
    slot 248 `rom_pwdet_sar2_init`. All three do MMIO only. This matches the tool's 3 contexts.
  - `txcal_debuge_mode` 0x6c: `rom_pbus_set_dco` uses P? only in `lhu` loads; P stays in s0
    and is never passed.
  - `wr_rx_gain_mem` 0x272: `rom_write_gain_mem` does MMIO only.
  - `bb_init` 0x6a: `txdc_cal_init` calls `txdc_cal_v70` with a0 = P+292+8i. `txdc_cal_v70`
    stores halfwords at s8+0 and s8+2 with s8 += 4 in a bounded loop, so the bytes written are ≥ 292.
  - `bt_tx_gain_init` 0x36: `bt_txpwr_freq` → `bt_chan_pwr_interp`. Neither stores through P.
  - `phy_11p_set` 0x80: slot 436 `rom_i2c_writeReg` tail-calls slot 432 `rom_chip_i2c_writeReg`.
    The leftover a4 is overwritten and the one `sw` is to an I2C MMIO register.
  - `phy_get_romfunc_addr` 0x38: `rom_phy_param_addr` (the modelled channel).
  - `rf_cal_data_recovery` 0x22: memcpy with destination P+288, so the floor is above 239.
  - `rom_noise_check_loop` 0x82: `phy_printf`.
  - `tx_ict_stg0_cal` 0x6a, `tx_pwctrl_init` 0x7c and `bt_tx_pwctrl_init` 0x17c reach
    `rfcal_pwrctrl` (see §3).
- **ROM roots (rev3).**
  - 0x4003aca0: slot 184 `rom_agc_reg_init` does MMIO only.
  - 0x4003ad3e: slot 120 `rom_bb_bss_cbw40` overwrites a5 before any use.
  - 0x4003ad7e: `rom_set_rx_comp`, as above.
  - 0x4003b17a: slot 532 `rom_tsens_dac_cal` does a byte store through a1, which writes byte 170. It then
    calls `rom_tsens_index_to_dac`, which only loads, and `rom_i2c_writeReg_Mask`.
  - 0x4003b248: slot 556 `rom_pll_vol_cal` reads a1 at entry, then overwrites it.
  - 0x4003b29c: slot 576 `rom_get_chan_target_power` stores through its non-P a2, which the
    caller set to sp+32. It then calls slot 296 `rom_get_rate_fcc_index`, which writes only via
    a1 = SP+12. That function contains a switch: the tool reports 10 successors, a superset of
    the 9 entries in the ROM jump table.
  - 0x4003b396: slot 360 `rom_temp_to_power` is pure.
  - 0x4003b60e: slot 140 `rom_set_noise_floor` does MMIO only.

All 24 verdicts agree with the tool.

## 3. Hand-reviewed stores
- **`rfcal_pwrctrl` (confirmed).**
  - `16(sp)` is written only at +0x32, from a4. No address inside this frame is passed to any
    callee. The a1 = SP+31 that it receives points into the caller's frame and is only read
    (+0x76).
  - s11 = sext8(a2-1) at +0x14/+0x38. It decrements at +0x194, and the loop exits at +0x48 once
    sext8(s11) < 0. So s11 is in [0,127] at +0x190 and +0x1e6.
  - All 3 contexts (×2 revisions) have a4 equal to P+370, P≥370 or P≥374. The `ctx_floor`
    check is real: setting the floor to 371 makes the run fail (exit 1, 4 unreviewed hits).
- **`txcal_gain_check`.** The loop counts are the constants 18 and 14, so it writes bytes
  14..145 whatever the data.
- **`phy_rfcal_data_sub`.** The word-restore arm (word stores across all of phy_param) runs
  only when a1 == 0. The sole referrer, `rf_cal_data_backup`, passes the constant 1 in a1.
- **The two setters.** Read directly; matches the reviewed rows.
- **`phy_set_rate` / `phy_set_rate_xiaomi`.** Not re-read; they rely on the snowball-05
  dispositions.
- **Calibration data.** None of the reviewed bounds depends on calibration contents, so
  malformed stored calibration (in domain under the PHY-namespace ruling) does not affect them.

## 4. Premises and the changes requested
Stated and verified:
- **ABI.** Stated.
- **RAM∪ROM union.** Stated. Only `eco3.ld` binds names that libphy/libbtbb define (29 names).
  `bt_funcs.ld` and `eco3_bt_funcs.ld`, which a default build also links, bind 0 of them. The
  25 undefined externals resolve to libc, libgcc, the critical-section functions, `sprintf`
  and `atan`.
- **Switch targets.** Stated.
- **A-MASK.** Stated, and it is used once, at 0x4003928c in rev3 only. Rev101 has no A-MASK row.

Requested changes:
- **C1. Hand-summary list is incomplete.** ESP-IDF's `phy_override.c` strongly overrides
  `phy_i2c_enter_critical(void)`, `phy_i2c_exit_critical(void)` and `phy_set_pwdet_power(bool)`
  as well as the two tsens functions. The tool analyses libphy's weak bodies for the first two,
  which slots 312/48 reach in P contexts (33 rows in rev3, 66 in rev101). The proof's claim that
  hand summaries replace only memcpy/memset, printf and the two tsens functions is therefore
  inaccurate. Add EXTERNAL entries (A-PROTO). I reran with them added: 117/3/0 and 123/3/0,
  unchanged.
- **C2. Returns are dropped on calls without P arguments.** `do_call` returns before analysing
  the callee when no argument carries P. By the tool's own model, 14 functions return P in a0
  or a1, all as leftovers: for example `register_chipv7_phy_init_param`, `phy_get_romfunc_addr`,
  `ram1_wifi_set_tx_gain`, `txcal_gain_check` and `rom_wifi_track_pll_cap`. Their callers are
  not roots.
  - State this as a premise (the internal-caller A-PROTO) or fix the tool.
  - My variant propagates those returns and promotes the callers to roots. It gives 147
    (rev3) / 152 (rev101) sites, 0 unreviewed hits, and one more reviewed site.
  - The callers outside the model are in libnet80211: `esp_phy_apply_phy_init_data` and
    `wifi_set_max_tpw`. Both overwrite a0 after the call.
  - A P returned in a1 is merged into a0, and that merge is where the single A-MASK P comes
    from. `rom_tsens_index_to_dac` returns a byte but leaves a1 = P+170, so the masked "P" is
    spurious. The proof should say this.
  - Also on the A-MASK site: the masked value is then ORed into an I2C command word that has
    constant high bits. These are not P's bits, so the ruling's no-recombination proviso is
    met, but the proof should say so.
- **C3. "phy_param holds no pointer" is unstated.**
  - Loads from P memory yield no atom.
  - `store()` records a P value stored into P memory only as a plain store row, with no retain
    row.
  - Justification: `.data.phy_param` has no relocations, and there are no P→P stores. My
    instrumented runs found zero P or stack-address stores into phy_param, in both revisions,
    with and without the C2 variant.
  - Ask: state this premise and make the tool emit a retain row for P→P stores.
- **C4. The no-wrap argument ("i < 2^31") is not enforced.**
  - Two places keep NN(None) when the sum can exceed 2^31: NN+NN with unbounded operands, and
    `addi` on an unbounded NN.
  - My strict variant, which drops NN in both places, gives the same verdicts.
  - Ask: either restate the bound (with P < 0x40000000, any i < 0xC0000000 suffices) or make
    the tool strict.
- **C5 (wording).** Say why `bt_funcs.ld`, `eco3_bt_funcs.ld` and `eco7.ld` are not passed with
  `--ld`. Say that the ROM `.data` image is the runtime initial content: ROM boot initialises
  it, and the region is ROM-reserved under `ets_rom_layout`.
- **C6 (wording).** Note that the analysis is value-agnostic: loaded values are NN or unknown.
  So in-domain malformed NVS or PHY calibration (the 12-18 ruling) is covered.

## 5. Setter callers
- **`chan14_mic_enable`.** In all 17 archives, no relocation, including section-symbol forms,
  names it. No C3 ROM script or symbol names it either; the only hits are esp32c2 and esp32c5
  scripts. ESP-IDF has no reference to it.
- **`phy_11p_set`.**
  - It has two callers:
    - `chip_v7_set_chan`+0xcc, gated by a byte load of 239(s2) (s2 = phy_param);
    - librftest `run_rftest_case` (+0x28b8).
  - librftest is linked only under `CONFIG_ESP_PHY_ENABLE_CERT_TEST`, which defaults to n
    (`esp_phy/CMakeLists.txt` 101-111).
  - Nothing else names it.
- **The gates.** `chan14_mic_cfg`'s call in `chip_v7_set_chan` (+0xba) is gated by
  a byte load of 230(s0). Both bytes are 0 in the `.data.phy_param` image.

## Mutation controls (my own)
- **M-R64a (binary).** I patched libphy `phy_rfpll.o` `correct_rfpll_offset`+0x6c from
  a halfword store through a2 to the same store at a2+4, so it writes P+230..231, and repacked the archive in
  `mut/`. The tool exits 1 with 4 unreviewed hits. It flags set_chan_freq_sw_start 0x2c and
  three transitive sites through set_rx_gain_param.
- **M-R64b (review file).** I raised `rfcal_pwrctrl`'s `ctx_floor` to 371. The tool exits 1:
  the P+370 and P≥370 contexts become hits, and the ≥374 context stays reviewed.

## Files
- Scripts: `tools/romconst.py`; `tool/ext.py` (C1); `tool/phyparam_summaries.py` (C2/C3/C4
  variants under the env vars `R64_NOARG_RET`, `R64_STRICT_NN` and `R64_RETP`).
- Outputs:
  - `s{3,101}.*`: reproduction;
  - `e*.out`: C1;
  - `v*.out`: C2;
  - `n*.out`: C4;
  - `mut3.out`, `mut371.out`: mutations.
