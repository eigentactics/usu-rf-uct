<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: seven entry branches on a constant argument are one-way in the default domain

**Status.** Approved by review 73 (independent Claude reviewer, coordinator-run, 2026-12-22;
`REVIEW-73.md`). The text below includes the reviewer's corrections.

**Domain.** ESP-IDF v6.1.1 with the default sdkconfig; the BT domain adds CONFIG_BT_ENABLED. The proof
depends on two defaults:
- CONFIG_ESP_PHY_ENABLE_CERT_TEST=n. The excluded librftest callers pass 0 or loaded values.
- CONFIG_ESP32C3_REV_MIN 3. See P2.

**Claim.** In that domain, each site below is reached only one way. It branches on the incoming `a0`,
unchanged since entry, and every in-domain entry into the body passes the same constant in `a0`.

| Body | Site | Branch at the site | In-domain `a0` | Outcome |
|---|---|---|---|---|
| `stop_tx_tone` | 0x2 | taken iff a0 == 2 | 1 | not taken |
| `stop_tx_tone` | 0x8 | taken iff a0 == 3 | 1 | not taken |
| `stop_tx_tone` | 0x14 | taken iff a0 != 1 | 1 | not taken |
| `rx_11b_opt` | 0xa | taken iff a0 == 0 | 1 | not taken |
| `phy_freq_correct` | 0x0 | taken iff a0 == 0 | 1 | not taken |
| `rom2_tsens_read_init1` | 0x4 | taken iff a0 == 0 | 0 | taken |
| `rom2_ulp_ext_code_set` | 0xe | taken iff a0 == 0 | 0 | taken |

Offsets are from each body's first byte in the pinned `libphy.a` (archive SHA-256 in
`sdk/c3-radio-archives.sha256`).

## Premises

**P1: no other entry.** None of the five bodies is declared in an ESP-IDF public header, named in ESP-IDF
C/C++/assembly source or a non-ROM linker script outside the prebuilt libraries, or has its address
taken. The last is checked anchor- and addend-aware.
- Every relocation in every member of the default-build archives (esp_wifi, esp_phy, esp_coex and the BT
  controller libraries) is resolved to a function's first byte (`tools/phy_caller_args.py`,
  `address_taken`).
- Within a member, this goes through the member's symbol table, so a section symbol or a local label
  plus an addend is resolved too.
- An undefined SYMBOL+ADDEND is resolved in the member that defines SYMBOL. This was added after review
  73, whose mutant M3 showed the 95e3ce2c tool missing it. The review's own scan of all 251,953
  relocations found no such reference landing on a function.
- Controls: `test_section_symbol_plus_addend_resolves_to_the_function` and
  `test_cross_member_symbol_plus_addend_lands_on_the_function`.

On the
pinned archives no call and no address resolves through a section symbol or a local label, and no direct
transfer leaves its function without a relocation (`anchor_resolution` in
`oracle/rv32/phy_caller_args.json`: all counts 0). So every entry is a direct call or tail call from code
in those archives, or from the ROM.

**P2: the ROM.** ROM code reaches a flash or IRAM body only through a pointer that some image stores.
Storing it needs a relocation that resolves to the body (P1 finds none) or ESP-IDF source naming it (P1
finds none). This is the argument already used in `evidence/c3-snowball-08/libphy/README-desk.md`
("ROM slots").

`rom2_tsens_read_init1` and `rom2_ulp_ext_code_set` are also assigned in `esp32c3.rom.eco7.ld` (`rom_ld`
in the table).
- These are plain assignments, not `PROVIDE`s. When the script is linked, it overrides the libphy
  definition, and image references bind to the ROM copy.
- `esp32c3.rom.eco7.ld` is linked only when CONFIG_ESP32C3_REV_MIN_FULL >= 101
  (`components/esp_rom/CMakeLists.txt`). The default is REV_MIN 3, so in the default build these names
  bind to libphy.
- Under REV_MIN 101 the script would remove the entries into the libphy bodies, not add any.
- The ROM ELFs (rev0, rev3, rev101) define these names only as ROM copies.

**P3: every default-build call site passes the constant.** The default-build direct call sites in
`oracle/rv32/phy_caller_args.json` (relational constant analysis per site, with sites in `librftest.a`
and `libbttestmode.a` set apart under CONFIG_ESP_PHY_ENABLE_CERT_TEST, default n):
Offsets are of the call instruction (the `jalr`/`jr` of an `auipc` pair), counted from the caller's
first byte.
- `stop_tx_tone`: 8 sites in `phy_ftm_delay_cal`, `txcal_work_mode`, `meas_tone_pwr_db`, `rfcal_rxiq`,
  `set_rx_gain_cal_iq`, `phy_rx_gain_check`, `rfcal_txcap` and `rfcal_pwrctrl`; a0 = 1 at every one.
  - Each site loads 1 into a0 itself. The `via` field on the `txcal_work_mode` and `rfcal_pwrctrl` rows
    concerns other registers, which those callers pass through from their own callers.
  - Two of the sites are tail calls: `rfcal_pwrctrl` +0x6e and `rfcal_txcap` +0x156 (`auipc t1` at
    +0x152, `jr t1`).
- `rx_11b_opt`: `ram1_phy_wakeup_init` +0x112 and `bb_init` +0x112, a0 = 1.
  - `ram1_phy_wakeup_init` starts at `.iram1`+0x10e of its member. The 95e3ce2c table gave
    section-relative offsets for it (+0x220, +0x172); the tool now gives function-relative ones.
- `phy_freq_correct`: `chip_v7_set_chan_offset` +0x52, a0 = 1.
- `rom2_tsens_read_init1`: `ram1_phy_wakeup_init` +0x64 and `rf_init` +0x60, a0 = 0.
- `rom2_ulp_ext_code_set`: `rom2_ulp_code_track` +0x68, a0 = 0.

The constants come from `li`/`mv` of a constant on every path to the call (the analysis keeps one
register file per path and merges only past 32, which would make the register unknown, not constant).
A reviewer can check each site with `riscv32-esp-elf-objdump -dr` on the named member.

**P4: a0 at the site is the entry a0.**
- `stop_tx_tone` and `phy_freq_correct`: the sites are the first instructions or follow only `li a5`
  and `lui/addi a4`, which do not write a0.
- `rx_11b_opt` (+0xa): the earlier instructions write a5, sp and a4, load into a4 and spill ra.
- `rom2_tsens_read_init1` (+0x4): the earlier instructions adjust sp and spill ra.
- `rom2_ulp_ext_code_set` (+0xe): the earlier instructions adjust sp, spill s0 and ra, and load a5
  and s0.

No instruction before any site writes a0, and none of these bodies has a path into the site other than
from entry, since each site lies before the first backward branch.

## Conclusion

By P1 and P2 every in-domain entry is one of the P3 call sites, so a0 at entry is the listed constant. By
P4 the branch at each site sees that value, so the outcome in the table is the only one in domain.

## How the screen witnesses it

Fixture cases with any other a0 are labelled by screen (ii) (`targets._phy_stub_domain`), and their twins
run at the listed constant. The regrade (`regrade.json`) shows the seven sites one-way. If this proof is
`tools/infeasible_sites.json` lists the seven sites (review 73). `stop_tx_tone`, `rx_11b_opt`,
`phy_freq_correct`, `rom2_tsens_read_init1` and `rom2_ulp_ext_code_set` are strong again, because each
body's other sites, if any, are still both ways.
