<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libphy desk pass (2026-12-21)

**Scope.** Every libphy.a ledger entry whose coverage is not `whole`: 100 entries.
- 15 are already terminal in `dispositions.json` (rig-gap, rom-internal-only, cert-test-only,
  disabled-by-esp-idf). They are unchanged and not repeated here.
- The other 85 are recorded in `desk.json`, one entry per body. 84 of them carry a snowball-05
  disposition (`evidence/c3-snowball-05/dispositions.json`, approved 2026-12-18). Those are
  re-checked here against the current rulings with independent tools. `rom_i2c_sar2_init_code`
  had no disposition.

This is a desk pass only: no board round and no ledger change. `dispositions.json` and the
snowball-05 record are unchanged; the coordinator's 2026-12-21 rulings on four bodies are recorded
in `dispositions-supersede-05.json` (with a history line) and in `desk.json`. The phy-summaries
follow-up (same day) completed the census behind two of them and restores their snowball-05
dispositions (proposal; see "Restored (2)" below).

| Outcome | Bodies |
|---|---:|
| reconfirmed no-c3-caller | 41 |
| reconfirmed cert-test-only | 31 |
| reconfirmed superseded-by-esp-idf | 8 |
| relabelled disabled-by-esp-idf (coordinator 2026-12-21) | 2 |
| restored no-c3-caller / cert-test-only (phy-summaries 2026-12-21; were analysis debt) | 2 |
| board proposal | 1 |

## Method

- **References.** `desk/refscan.py` is libpp's anchor- and addend-aware scan, with its archive
  list taken from `sdk/c3-radio-archives.sha256`. It covers 19 archive files, including
  `librftest.a`, `libbttestmode.a` and the BLE-mesh and OpenThread archives that the snowball-05
  search left out. Data relocations count. Control: `rom_set_chan_reg` (2 references, as recorded
  in `relocs.out.txt`). Output: `desk/refscan.json`.
- **ESP-IDF.** `grep -w` over `components/`, `examples/` and `tools/` in v6.1.1 (C, H, S, ld, lf,
  CMake), with other chips' directories dropped. Each hit's guard is read and recorded in
  `idf_refs`. The ESP32-C3 ROM linker scripts assign 54 libphy body names as plain assignments: 28 in `esp32c3.rom.eco3.ld` (linked with the default REV_MIN 3) and 37 in `esp32c3.rom.eco7.ld` (REV_MIN >= 101 only). An earlier version of this sentence named only `rom_i2c_sar2_init_code`; corrected 2026-12-22 (review 73, phy-argscreen; `rom_ld` in `oracle/rv32/phy_caller_args.json`).
- **ROM slots.** A RAM body can sit in a ROM function-pointer slot only if some image stores its
  address, and every such store needs a relocation. Bodies with no outside reference therefore
  need no slot trace. The superseded bodies are stored into g_phyFuns by `phy_get_romfunc_addr`,
  but through symbol-named relocations that resolve to ESP-IDF's strong definitions. A slot
  reader therefore reaches ESP-IDF's function, never the retail body.
- **phy_param writers.** See "Open" below. `desk/phyparam_writers.py` runs a CFG dataflow over
  RAM archives, and `desk/romparam.py` traces the ROM listings without reading comments.

## Reconfirmed (80)

- **no-c3-caller (41).**
  - 38 have no outside reference in any of the 19 archive files.
  - The ESP-IDF mentions are not C3 callers:
    - `phy_eco_version_sel` is called only under `#if CONFIG_IDF_TARGET_ESP32S2`.
    - `phy_set_wifi_mode_only` is only declared, in `esp_private`.
    - `phy_reg_check` has a weak stub of the same name in the ieee802154 example, which has no
      C3 target.
  - `tx_state_set`, `wifi_rifs_mode_en` and `get_rfrx_sat` are transitive: their only callers
    have no reference.
- **cert-test-only (31).** Every reference is in `librftest.a` or `libbttestmode.a`, which link
  only with `CONFIG_ESP_PHY_ENABLE_CERT_TEST` (default n; `esp_phy/CMakeLists.txt:102-111`), or in
  bodies that are themselves cert-test-only or no-c3-caller. Under the 2026-12-20 Kconfig ruling,
  this label is the librftest case of disabled-by-esp-idf.
- **superseded-by-esp-idf (8).**
  - Five are defined weak in libphy and strong in `phy_override.c`, which every C3 link
    includes through `-u include_esp_phy_override` under `CONFIG_ESP_PHY_ENABLED`, default y.
    Every reference to them is symbol-named.
  - `tsens_temp_read1`, `tsens_dac_cal1` and `tsens_dac_to_index` are reached only through the
    superseded `phy_get_tsens_value`.

## Relabelled (2): cert-test-only → disabled-by-esp-idf

Approved by the coordinator on 2026-12-21 and recorded in `dispositions-supersede-05.json`.

snowball-05 missed an ESP-IDF source caller for each of these two bodies. Each newly found call
site is also compiled out by default, so both bodies stay terminal:
- **`phy_track_temp_debug`:** `phy_init.c:298`, under `CONFIG_ESP_PHY_PLL_TRACK_TEMP_DEBUG`
  (default n, depends on `ESP_PHY_DEBUG`).
- **`phy_freq_mem_backup`:** `phy_init.c:580/595` (`esp_mac_bb_power_up`/`_down`), under
  `CONFIG_MAC_BB_PD`, which is `ESP_PHY_MAC_BB_PD` (default n).

## Restored (2): the phy_param flag writers behind chan14_mic_cfg and phy_11p_set

The coordinator ruled on 2026-12-21 that both bodies move from their snowball-05 terminal
dispositions to analysis debt until the call sites below had callee summaries. The phy-summaries
pass (below, "Callee summaries") supplies them: no callee reachable with a phy_param pointer can
write byte 230 or 239, so both snowball-05 dispositions are restored (`chan14_mic_cfg`
no-c3-caller, `phy_11p_set` cert-test-only), recorded in `desk.json` and
`dispositions-supersede-05.json`.

`chip_v7_set_chan` (whole) calls these two bodies only when a phy_param flag byte is non-zero:
- `chan14_mic_cfg` when byte +230 is set;
- `phy_11p_set` when byte +239 is set.

The approved snowball-05 basis is that only the body's own setter writes the byte. That setter is
`chan14_mic_enable` for +230 and `phy_11p_set` itself for +239; it covered ROM with a scan for
constant-address stores (`c3-snowball-05/phy-param-flags/romscan.py`).

That ROM scan cannot see the real ROM channel:
- `phy_get_romfunc_addr` calls ROM `rom_phy_param_addr(&phy_param)`.
- That function stores the pointer in the ROM `.bss` word `phy_param_rom` (0x3fcdf830 in both
  rev3 and rev101; rev0 has no such symbol).
- ROM code then reads phy_param through that word: 12 functions in rev3 and 17 in rev101.

This pass narrows the gap but does not close it:
- **RAM writers (`phyparam_writers.out.txt`).** Byte 230 has one writer, `chan14_mic_enable`
  +0x8, and byte 239 has one, `phy_11p_set` +0x1a.
  - The archives covered are libphy, libbtbb, libcoexist, libbtdm_app (and _flash), libpp and
    libnet80211.
  - Control: both setters are found.
  - Three groups of other stores were read by hand, and none reaches either byte:
    - `txcal_gain_check`'s loops are bounded (18 and 14 iterations) and write bytes 14..145.
    - `phy_rfcal_data_sub`'s word-restore arm never runs: its only reference is
      `rf_cal_data_backup`, which passes 1.
    - `phy_set_rate` and `phy_set_rate_xiaomi` are themselves cert-test-only or no-c3-caller.
  - `rf_cal_data_recovery`, the stored-calibration path, writes bytes 288..531, 218 and 220.
    `correct_rfpll_offset`, which receives phy_param+226, writes only +226..227.
- **ROM writers (`romparam-rev3.out.txt`, `romparam-rev101.out.txt`).** No ROM store through a
  phy_param_rom-derived base reaches either byte. Control: `rom_phy_param_addr`'s store to the
  word is found.
- **Open before this pass.** A phy_param-derived pointer is live in an argument register at 107
  RAM and 29 (rev3) / 36 (rev101) ROM call-site rows of the two censuses above. Most are
  g_phyFuns/rom_phyFuns indirect calls. Under the 2026-12-21 points-to ruling (A-EXT is not a bare
  premise) the writer claim needed a callee summary or resolved slot targets for each site.

### Callee summaries (`desk/phyparam_summaries.py`)

One interprocedural dataflow over libphy.a + libbtbb.a (relocations, anchors and addends
resolved) and the ROM listing of one revision (addresses computed, never read from objdump
comments). It tracks phy_param + K (P), the PHY function-table pointer, function pointers loaded
from table slots, and stack slots, and summarises every callee per argument context.

1. **Table contents.** The table is the ROM `.data_phyrom` image of `g_phyFuns_instance`
   (rev3 0x3fcdf300, rev101 0x3fcdf35c; 174 words, `rom_phyFuns` initialised to point at it)
   plus every store the census sees through the table pointer, in all of libphy, libbtbb and
   ROM: exactly the 39 slot overrides in `phy_get_romfunc_addr` (both of its ROM-version arms are
   taken). Nothing else writes the table or `rom_phyFuns`; the only writes of `g_phyFuns` and
   `phy_param_rom` are `phy_get_romfunc_addr` (table pointer) and `rom_phy_param_addr`
   (&phy_param); no ALU op is applied to the table pointer; the only time it leaves the model is
   as a leftover register to `phy_set_tsens_power(bool)` (rev101, arity 1). An indirect call through a
   slot reaches every value that slot can hold (ROM image and override); a slot with no known
   content would be an open site.
2. **Callees.** Direct calls resolve by name to the libphy body and, when a C3 ROM script binds
   the name, to the ROM body as well (the union, whichever the link picks), and by address
   through ROM `fixed.text` stubs. Switch `jr`s take their targets from the ROM image words or
   the object's `.rodata` relocations. Hand summaries replace a body only for: `memcpy`/`memset`
   (C contract: writes `[dst, dst+n)`), console printf (`phy_printf`, `ets_printf`,
   `ets_vprintf`; no `%n`, pt-arity ruling), and the ESP-IDF C definitions that override or fill
   libphy names (`phy_override.c`: tsens value/power, I2C critical sections, pwdet power;
   `phy_init.c`: `phy_enter_critical`/`phy_exit_critical`; A-PROTO). Everything else with P in an
   argument and no body is reported `open`. Returns are tracked per register, also from callees
   passed no pointer (their callers become roots: "p-returner" in the output).
3. **Indices.** `P + i` keeps a lower bound when `i` is provably non-negative and below 2^31
   (zero-extending loads, `andi`/`srli`/`zext`, bounded `mul`/`slli`/sums, constant sets cut by
   branch refinement); otherwise the offset is unknown and any store through it is a hit. A
   pointer stored into phy_param itself is a retain row (premise: it holds no pointer; none
   occur).
4. **Reviewed rows** (`desk/phyparam_reviewed.json`, 14 rows) are hits read by hand: the two
   setters, `phy_set_rate`/`_xiaomi` (cert-test-only / no-c3-caller bodies),
   `phy_rfcal_data_sub` and `txcal_gain_check` (as above), and `rfcal_pwrctrl` +0x190/+0x1e6
   (writes `a4 + [0, 127]`; the tool checks `a4 >= P+370` in every context it is applied to;
   `PROOF-phyparam-summaries.md`). A reviewed key no row matches fails the run.
5. **Coverage of the earlier census.** `--prior` checks that every call-site escape row of
   `phyparam-writers.out.txt` and `romparam-revN.out.txt` is one of the summarised sites: 126
   rows (rev3) and 133 (rev101), none missing.

| | rev3 | rev101 |
|---|---:|---:|
| roots (functions that materialise P or receive it from a call) | 119 | 125 |
| summarised (callee, argument context) pairs | 629 | 677 |
| call sites in the roots passing P (RAM / ROM) | 130 (88 / 42) | 140 (91 / 49) |
| sites whose whole callee closure writes neither byte | 127 | 137 |
| sites reaching only reviewed rows (`rfcal_pwrctrl`, reached from `tx_ict_stg0_cal`, `tx_pwctrl_init` and `bt_tx_pwctrl_init`) | 3 | 3 |
| unreviewed hits | 0 | 0 |

Independent review: `REVIEW-64-phyparam-summaries.md` (APPROVE-WITH-CHANGES; C1-C6 applied, see
`PROOF-phyparam-summaries.md` §5). Outputs: `desk/phyparam-summaries-rev{3,101}.out.txt` (every context with its stores, calls and
the site table) and `.json` (site table, overrides, census rows). Controls:
`desk/check_summaries.sh` assembles `desk/ctl_summaries.S` (seven channels: table slot, spilled
slot passed by address, ninth argument, retain, returned pointer, unresolved call, near miss;
plus a pointer stored into phy_param and a pointer returned by a callee passed none)
and checks each verdict, plus two mutations (no table install: the call becomes open; the callee
writes 229: no hit). The real setters are the positive control in the run itself (the two
reviewed setter rows must match, or the run reports them stale).

**Setter callers.** `chan14_mic_enable`: no relocation names it in any pinned archive
(`refscan.json`), no ESP-IDF source or C3 ROM script mentions it, no C3 ROM symbol has the name,
and no table slot holds it. `phy_11p_set`: relocations only from `chip_v7_set_chan` +0xcc (gated
on byte 239, whose only writer is `phy_11p_set` itself; `phy_param` starts with it 0) and
`librftest.a` `run_rftest_case` (cert-test-only); no ESP-IDF source mention and no table slot.
Neither setter has an in-domain caller, so neither flag byte becomes non-zero in the domain.

## Board proposal (1): P-SAR2-COLD, `rom_i2c_sar2_init_code`

**Why it is still open.**
- `esp32c3.rom.eco3.ld` binds the body to ROM, so only a `C3_ROM_OVERRIDE` image runs this C.
  Because it is a naked trampoline, JTAG measures it (12-18 ruling).
- Its only caller is `rom1_phy_i2c_init1` +0x3f4 (whole), which makes the call when the
  g_phyFuns +440 I2C read of the SAR2 initial-code field returns 0.
- The A3 JTAG round found that field non-zero on warm boots. The README records 0x000 after
  power-on.

**Route.**
1. Build the A3 override + JTAG image, with `app_main` delaying Wi-Fi start by about 15 s.
2. Power-cycle the board (port power off/on, or the owner unplugs and replugs it). Neither a
   serial open nor an openocd reset is a power-on reset.
3. Attach openocd without a reset.
4. Arm the trampoline and its C body, then resume.

**Expected caller:** `rom1_phy_i2c_init1`.

Coordinator 2026-12-21: this is a board proposal. The board agent checks whether the bench host can
power-cycle the USB port (uhubctl or similar); if it cannot, the body is a rig-gap until the owner
replugs the board.

## Regenerate

```sh
source ~/esp/esp-idf/export.sh
D=evidence/c3-snowball-08/libphy/desk
python3 -I $D/refscan.py $D/refscan.json rom_set_chan_reg <the 85 names in ../desk.json>
L=$IDF_PATH/components
python3 -I $D/phyparam_writers.py 230,239 $L/esp_phy/lib/esp32c3/libphy.a $L/esp_phy/lib/esp32c3/libbtbb.a \
  $L/esp_coex/lib/esp32c3/libcoexist.a $L/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a \
  $L/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app_flash.a $L/esp_wifi/lib/esp32c3/libpp.a \
  $L/esp_wifi/lib/esp32c3/libnet80211.a > $D/phyparam-writers.out.txt
# ROM listings are not committed: objdump -d ~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_rev{3,101}_rom.elf
python3 -I $D/romparam.py 3fcdf830 230,239 rev3.dis > $D/romparam-rev3.out.txt
# callee summaries (per revision N in 3, 101; ~15 s each), then the controls
R=~/.espressif/tools/esp-rom-elfs/20260528; LD=$L/esp_rom/esp32c3/ld
python3 -I $D/phyparam_summaries.py --rev N --rom-dis revN.dis --rom-elf $R/esp32c3_revN_rom.elf \
  --ld $LD/esp32c3.rom.ld --ld $LD/esp32c3.rom.eco3.ld --ld $LD/esp32c3.rom.api.ld --ld $LD/esp32c3.rom.libgcc.ld \
  --reviewed $D/phyparam_reviewed.json --prior $D/phyparam-writers.out.txt --prior $D/romparam-revN.out.txt \
  --json $D/phyparam-summaries-revN.json $L/esp_phy/lib/esp32c3/libphy.a $L/esp_phy/lib/esp32c3/libbtbb.a \
  > phyparam-summaries-revN.out   # committed with an SPDX header as $D/phyparam-summaries-revN.out.txt
$D/check_summaries.sh
```
