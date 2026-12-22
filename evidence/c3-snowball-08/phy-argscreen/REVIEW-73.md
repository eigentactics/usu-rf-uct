<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 73: PROOF-entry-branches (claude/phy-argscreen 95e3ce2c)

Reviewer: independent Claude subagent, read-only on the repo. Work dir `~/scratch/review-73/`.
I re-derived the caller set and a0 values with my own tools before reading the branch's census.

## Verdict per site

| Body | Site | Branch (verified) | In-domain a0 | Outcome | Verdict |
|---|---|---|---|---|---|
| stop_tx_tone | 0x2 | `beq a0,a5(=2)` | 1 | not taken | APPROVE |
| stop_tx_tone | 0x8 | `beq a0,a5(=3)` | 1 | not taken | APPROVE |
| stop_tx_tone | 0x14 | `bne a0,a5(=1)` | 1 | not taken | APPROVE |
| rx_11b_opt | 0xa (.iram1+0x148) | `beqz a0` | 1 | not taken | APPROVE |
| phy_freq_correct | 0x0 | `beqz a0` | 1 | not taken | APPROVE |
| rom2_tsens_read_init1 | 0x4 | `beqz a0` | 0 | taken | APPROVE |
| rom2_ulp_ext_code_set | 0xe | `beqz a0` | 0 | taken | APPROVE |

All seven sites are APPROVED under the default build, i.e. with CONFIG_ESP_PHY_ENABLE_CERT_TEST=n and
ESP32C3_REV_MIN=3. The proof text needs CHANGES, but none of them affects a verdict (see below).

## What I checked independently

1. **Archives.** All 17 pinned archives match `sdk/c3-radio-archives.sha256` in `~/esp/esp-idf` (v6.1.1).
   They are also the only ESP32-C3 prebuilt `.a` files in the tree. I extracted them with my own `ar`
   parser (`tools/arx.py`).
2. **Relocation scan, all 17 archives, 251,953 relocations** (`tools/scan2.py`, pyelftools). Each
   relocation is resolved by name, through a local symbol or section anchor plus addend in the same
   member, and through an undefined symbol plus addend against every global definition in the 17
   archives. I checked every relocation type, including R_RISCV_32 data words. Result: 22 references,
   all `R_RISCV_CALL` with addend 0 and no data or address-taken reference.
   - **Default build, 14 sites.** stop_tx_tone ×8 (phy_ftm_delay_cal, txcal_work_mode,
     meas_tone_pwr_db, rfcal_rxiq, set_rx_gain_cal_iq, phy_rx_gain_check, rfcal_txcap, rfcal_pwrctrl);
     rx_11b_opt ×2 (ram1_phy_wakeup_init, bb_init); phy_freq_correct ×1 (chip_v7_set_chan_offset);
     rom2_tsens_read_init1 ×2 (ram1_phy_wakeup_init, rf_init); rom2_ulp_ext_code_set ×1
     (rom2_ulp_code_track; same member, local symbol).
   - **librftest.a, 8 sites** (cert-test, excluded): test_txtone_pwr, get_rx_buffer1, get_rx_tone_pwr,
     force_txtone, rx_gain_comp, rftest_optimize, run_rftest_case ×2. libbttestmode.a has none.
   - **No cross-object SYMBOL+addend into another function.** No undefined function symbol plus
     addend lands on any function's first byte anywhere in the 17 archives (`tools/scan3.py`; all
     1,029 resolvable ones have a data base).
3. **No unrelocated entry.** Each of the five bodies has its own `.text.*` section, except rx_11b_opt in
   `phy_reg.o .iram1`. The function before it, `rx_agc_reg_opt`, ends in `ret`, so there is no
   fall-through. Every jump or branch in phy_reg.o, phy_tsens.o and phy_track.o has a relocation (50/50
   in phy_reg.o, with the filter checked against a known-positive count).
4. **a0 at each site** (`tools/a0.py` walks back from the call and stops at any branch target or call;
   a join between the write and the call would be reported). At all 14 default-build sites, a0 is set by
   `li` 1–8 bytes before the call, and no branch target lies in that window. Every value is the listed
   constant: 1 for stop_tx_tone, rx_11b_opt and phy_freq_correct; 0 for tsens and ulp. None is loaded,
   so nothing comes from NVS or calibration data, and the PHY-namespace ruling does not apply.
5. **Excluding the cert-test callers matters.** rx_gain_comp passes 0, get_rx_buffer1 passes 0,
   rftest_optimize passes 1 (tail call), run_rftest_case passes `lw a0,0(s0)` and `lbu a0,0(s0)`. The
   exclusion rests on esp_phy/CMakeLists.txt:102-135, which links librftest/libbttestmode only under
   CONFIG_ESP_PHY_ENABLE_CERT_TEST, and Kconfig:142-144 (`default n`).
6. **ESP-IDF sources and headers.** Grepping all of v6.1.1 (excluding `.a` files) for the five names
   finds only `esp32c3.rom.eco7.ld:64,111`, plus other chips' ROM scripts. No C, assembly, header or
   `.lf` file names them.
7. **ROM.** The rev0 and rev3 ROM ELFs define none of these names. rev101 defines its own
   `rom2_tsens_read_init1`, `rom2_ulp_ext_code_set` and `__call_rom2_ulp_ext_code_set`, which are ROM
   copies. ROM cannot name a flash or IRAM body, and no image relocation stores one of these bodies'
   addresses (item 2), so no ROM path enters them.
8. **P4.** I read each body's disassembly. No instruction before any site writes a0. No branch in any
   body targets an address at or before its site (stop_tx_tone has 6 branches, rx_11b_opt 2,
   phy_freq_correct 4, tsens 1, ulp 1).

## Census spot-check (tools/phy_caller_args.py)

- I re-ran the tool at 95e3ce2c against the real IDF for these 5 bodies (`base.json`). The output equals
  the committed `oracle/rv32/phy_caller_args.json` for all 5.
- Its sites match mine one-to-one. Its offsets are the `jalr` address, mine the `auipc` (+4). Constants,
  the non-default list and `rom_name` (true for tsens and ulp) agree too.
- Scope difference, not material: the tool's LIBDIRS leaves out libble_mesh ×2 and libopenthread_br.
  Those are non-default, and my scan of them found no references.

## Mutation control

I planted `mut.o` (`mut/mut.S`) into a copy of libphy.a in a fake IDF_PATH. It holds three mutations:

| Mutation | My scan + a0.py | phy_caller_args.py |
|---|---|---|
| M1: `li a0,5; call stop_tx_tone` | found: "li a0,5" | **found**: a0 becomes {1,5}; the screen gains [[0,5]] |
| M2: `lbu a0,%lo(phy_param)(a5); tail rom2_tsens_read_init1` | found: "lbu a0" | **found**: a0 becomes unknown; the constant and screen are dropped |
| M3: `.word rx_agc_reg_opt+0x9a` (lands on rx_11b_opt) | found (scan2 resolves it to phy_reg.o .iram1+318) | **MISSED**: rx_11b_opt is still unconstrained=[] and constant a0={1} |

M3 shows a gap in the tool. In `address_taken`, an "external+addend" reference marks the *base* symbol
as taken, not the function the address lands in. For calls the same case goes to `calls_unresolved`,
which fails loudly; data references fail silently. No such reference exists in the pinned archives
(item 2), so this proof is unaffected. Fix: resolve undefined SYMBOL+ADDEND against the defining
member's function table, and add M3 as a control in test_phy_arg_domain.

## CHANGES to the proof text (none blocks a site)

1. **P2 is wrong on the facts.**
   - The ROM script entries are plain assignments, not `PROVIDE`s:
     `rom2_tsens_read_init1 = 0x40001b00;` and `rom2_ulp_ext_code_set = 0x40001e2c;` in
     esp32c3.rom.eco7.ld.
   - A plain assignment overrides an object's definition. I tested this with the pinned ld: a call to
     `foo` bound to the script's 0x40001e2c, not to the object's `foo`.
   - The correct argument has two parts. eco7.ld is linked only when ESP32C3_REV_MIN_FULL ≥ 101
     (esp_rom/CMakeLists.txt:246-247), and the default is REV_MIN_3, so in the default build the names
     bind to libphy. Even under REV_MIN_101, the script would remove entries into the libphy bodies,
     not add any.
   - The same wrong comment appears in the tool's docstring and at the `rom_names` line ("ROM
     PROVIDE()s: a definition in the image wins").
2. **P3 offsets are inconsistent.** "ram1_phy_wakeup_init +0x220" and "+0x172" are `.iram1` section
   offsets. The function starts at .iram1+0x10e, so the function-relative jalr offsets are +0x112 and
   +0x64. The other callers' offsets are function-relative only because those functions sit at offset 0
   of their own sections. Say which convention is used.
3. **P3 misses a tail call.** The proof says the rfcal_pwrctrl site is a tail call. **rfcal_txcap
   (+0x152, `auipc t1; jr t1`) is a tail call too.**
4. **P1 overstates the tool.** It says the tool attributes SYMBOL+ADDEND to the function it lands in.
   That is true within an object but not across objects (M3). Qualify the claim, or fix the tool as
   above.
5. **State the domain.** Write both dependencies explicitly: CONFIG_ESP_PHY_ENABLE_CERT_TEST=n (the
   excluded callers pass 0 and loaded values) and the default ESP32C3_REV_MIN (see change 1).

## Reproduce

```sh
cd ~/scratch/review-73
P=~/.espressif/python_env/idf6.1_py3.12_env/bin/python
$P -I tools/scan2.py ex stop_tx_tone,rx_11b_opt,phy_freq_correct,rom2_tsens_read_init1,rom2_ulp_ext_code_set
$P -I tools/scan3.py ex
(cd ex/esp_phy_lib_esp32c3_libphy.a && $P -I ../../tools/a0.py phy_tx_cal.o rfcal_pwrctrl stop_tx_tone)  # per site
# tool baseline and mutation: base.json, mutout.json (IDF_PATH=mut/idf)
```
