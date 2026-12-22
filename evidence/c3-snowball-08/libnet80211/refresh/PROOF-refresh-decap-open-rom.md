<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-refresh-decap-open-rom: ieee80211_crypto_decap 0x6, with its slot and ROM readers counted

Author: n80-refresh (libnet80211 fan-out), 2026-12-21. **Approved by independent review 66**
(2026-12-21; text nit T2 applied). The entry is in `tools/infeasible_sites.json`. Same method as
PROOF-ht-open-rom (strength-ht2, approved by review 56): guardnn for the flash callers, and review
56's own CFG dataflow tool (`infeasible-review-56/tools/taint56.py`, unmodified) for the
`net80211_funcs` slot readers, flash and ROM.

Archive: `libnet80211.a` sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`,
member `ieee80211_crypto.o`.

## Site

| Body | Site | Instruction | Before it | Other one-way sites |
|---|---|---|---|---|
| `ieee80211_crypto_decap` | 0x6 | `bnez a0` | `addi sp`, `sw ra`, `sw s0` | none |

The NULL arm calls `wifi_log` and then `j .`. If approved, `ieee80211_crypto_decap` becomes `strong`.
(strength-out listed it "proof (not written)"; it was skipped because the ROM side had no tool then.)

## Claim

In every in-domain execution, `ieee80211_crypto_decap` is entered with `a0` (the node) non-NULL.

## Argument

1. **Which code is linked.** `esp32c3.rom.ld:908` has `/* ieee80211_crypto_decap = 0x4000189c; */`
   (commented out), and no other default C3 ROM script binds it. Only `esp32c3.rom.eco7.ld:40` binds
   it to ROM, and that script is used only with `CONFIG_ESP32C3_REV_MIN_101` (default: rev 3), which
   is disabled-by-esp-idf (ruling 2026-12-21, libpp desk-4 questions). So the default image links the
   flash body. The ROM's own copy at 0x4000189c is a different body; ROM code calling it never enters
   the flash body.
2. **Every relocation naming the body** (guardnn `callers.py`, all 17 archives;
   [guarded-args.txt](guarded-args.txt), `ieee80211_crypto_decap` block):
   - three direct calls, all with `a0` NN: `hostap_input` +0x4e0, `hostap_input` +0x5f6,
     `sta_input` (`.wifirxiram.55`) +0xec. With `GUARDNN_NO_PLUS=1` the verdicts are unchanged;
   - two `REF` lines, `net80211_funcs_init` +0x14a/+0x14e (HI20/LO12 address formation), which stores
     the address at +0x152 `sw a5,96(a0)`: slot 96 of the table `net80211_funcs` points to (the store
     just before is `sw a5,92(a0)`, `ieee80211_ampdu_reorder`, whose slot number review 56 F3
     confirmed by simulating this function);
   - no `MID` line.
3. **No flash code reads slot 96.** `taint56.py flash` over `objdump -dr` of each of the 17 pinned
   archives seeds on every `net80211_funcs` LO12 relocation (20, all in libnet80211.a) and follows the
   table pointer over each function's CFG. The slot reads are 132, 192, 196, 200, 204, 208 and 212
   only ([rom-slot96.txt](rom-slot96.txt)), the same set as review 56 F4. Review 56 also found the only
   other escape of the table pointer in flash is `net80211_funcs_deinit` passing it to `free`.
4. **ROM reads of slot 96 are in ROM `sta_input` only, which is unreachable.** `taint56.py rom` over
   rev0, rev3 and rev101, both with objdump's comments and comment-stripped with `LO12SEED=1`
   (review 56's comment-independent mode), finds exactly one slot-96 read per revision, in the ROM
   copy of `sta_input` (rev0 0x400444ae, rev3 0x40044cc8, rev101 0x40046ad6). The per-revision event
   totals (66/67/61, and 64 for rev101 comment-stripped) are review 56's de-duplicated counts; only the
   slot-96 row is load-bearing. Review 56 F2 (approved) showed the
   ROM `sta_input` copy cannot run in any image: no instruction, constant or data word in any
   revision references it or its `__call_` stub, `sta_input = rom_sta_input` is commented out in the
   eco3 and eco7 scripts, nothing in the archives or IDF references `rom_sta_input`, and
   `net80211_funcs_init` puts the flash `sta_input` into slot 88, which is what ROM pp code calls.
5. So every entry into the flash body is one of the three direct calls of step 2, and each passes a
   non-NULL `a0`.

## Domain points

- **Registers, not memory.** As in PROOF-ht-guarded-args: the guard tests the register that is
  passed; no task, ISR or app callback (log hook included) can change it; only `s0`–`s11` are kept
  across calls.
- **Scope.** The claim is only that the node argument is non-NULL at entry; no frame contents are
  involved.
- **No faults-first, no retail UB window.**
- **Chip revision.** Holds for the default minimum revision (3). A rev101 build binds the ROM copy;
  that configuration is disabled-by-esp-idf.

## Reproduction

    # flash callers (from refresh/): see guarded-args.sh
    # slot readers (review 56 tools, unmodified):
    T=../../infeasible-review-56/tools
    for r in rev0 rev3 rev101; do
      E=~/.espressif/tools/esp-rom-elfs/20260528/esp32c3_${r}_rom.elf
      riscv32-esp-elf-objdump -d $E > $r.dis            # not committed (ROM disassembly)
      python3 $T/taint56.py rom $r.dis | grep SLOT-READ
      sed 's/#.*$//' $r.dis > $r.nc.dis
      LO12SEED=1 python3 $T/taint56.py rom $r.nc.dis | grep SLOT-READ
    done
    while read h p; do riscv32-esp-elf-objdump -dr $IDF_PATH/$p > a.dis
      python3 $T/taint56.py flash a.dis | grep SLOT-READ; done < ../../../../tools/c3-radio-archives.sha256
