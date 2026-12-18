<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma W: ROM readers of the `pp_wdev_funcs` slots of five libpp bodies

For independent review, on its own. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. The
one-site proofs for `ppEnqueueTxDone`, `ppResortTxAMPDU`, `ppProcTxSecFrame`, `ppAssembleAMPDU` and
`ppCalTxAMPDULength` build on it.

**Domain** (coordinator ruling, 2026-12-18): for a ROM-bound body the caller set is the
`C3_ROM_OVERRIDE` image. That is the flash callers that resolve to the libpp body, plus ROM code that
reaches it through `pp_wdev_funcs` or another slot. This lemma covers the ROM part.

## Statement

In each C3 mask ROM (rev0, rev3, rev101), a `pp_wdev_funcs` slot below is loaded and called only at
these sites. Each site loads the table through `pp_wdev_funcs` (0x3fcdf958), loads the slot, and
calls it (`jalr`) directly:

| Slot | Flash body (`wdev_funcs_init`) | ROM call sites (function, rev0 / rev3 / rev101) |
|---|---|---|
| +196 | `ppCalTxAMPDULength` | `ppProcessTxQ` 0x4003f29e / 0x4003fd60 / 0x4004238e |
| +200 | `ppResortTxAMPDU` | `lmacEndFrameExchangeSequence` ×2 (0x4003cfec, 0x4003d05c / 0x4003daba, 0x4003db2a / 0x400402ce, 0x400403e2); `ppTask` 0x4003fe2e / 0x400408f0 / 0x40042e60 |
| +216 | `ppProcTxSecFrame` | `ppTxPkt` 0x4003e8ae / 0x4003f36a / 0x40041a9c |
| +224 | `ppEnqueueTxDone` | `lmacTxDone` 0x4003bf44 / 0x4003c9fc / 0x4003f3e4 |
| +344 | `ppAssembleAMPDU` | `ppCalTxAMPDULength` 0x4003f712 / 0x400401d4 / 0x40042784 |

The addresses are of the slot load (`lw rX,N(table)`). The call follows within 2–5 instructions
(rev101 `ppTask`: through `j` to 0x40042e26). The slot value is used only as that call's target.
No flash code reads the table: only `wdev_funcs_init` and `wdev_funcs_deinit` reference
`pp_wdev_funcs`, in all 19 esp32c3 archives.

The lemma says which ROM code calls each body. Whether a reader is live in the override image, and
what arguments it passes, belong to each one-site proof.

## Method (tools and outputs in this directory)

1. **Slot map** (`tools/slotmap.py`, `out/slotmap.txt`). Built from flash `wdev_funcs_init`, which
   allocates 784 bytes, keeps the table in `a5`, and stores through `a5` and `a4` = `a5`+128 / +256 /
   +384 / +512. Result: 191 slots. It agrees with the earlier audits (172 `ppTxPkt`, 196, 200, 212
   `ppMapTxQueue`, 216, 224, 328 `pm_on_data_tx`, 344, 632 `pm_tbtt_process`).
2. **Every table load** (`tools/tableloads.py`, `out/tableloads-*.tsv`). Every `lw rX,-1704(rY)`,
   with `rY` resolved by a backward walk over all CFG predecessors.
   - Loads whose base is `lui 0x3fce0` on every path: 320 / 314 / 303.
   - `ppTask` keeps that base in a callee-saved register set before its loop: 13 / 12 / 14 more loads.
   - Total: 333 / 326 / 317.
   - rev101 has two more `-1704` loads, in `r_lld_cca_chan_sel_1`/`_2`. Their bases are computed
     (`add`) BT channel-table addresses, not `pp_wdev_funcs`.
   - Review 14's `scan3.py` found its starts by matching a `lui` in the same function. It started
     from 333 / 326 / **298**, so it missed 19 rev101 loads, including `ppCalTxAMPDULength`'s +344
     read.
3. **Forward walk from every table load** (`tools/scan3x.py`, `out/scan3x-*.tsv`). This is review
   14's walk unchanged, started from the complete list above. It tracks register copies, `addi`
   offsets and stack spills along the CFG, and reports every memory use through a table-derived
   register, every escape into an argument register at a call, and every store of one to memory.
   - Stores to memory (`ESCAPE-STORE`): 0 in every revision.
   - Derivations it cannot model: 0.
   - Calls through the table pointer itself: 0.
   - The table-slot uses of 196/200/216/224/344 are the 7 per revision in the table above.
4. **Cross-check over every operand** (`tools/slotbase.py`, `out/slotoperands-*.tsv`). Every load
   or store with displacement 196/200/216/224/344 anywhere in each ROM (311 / 314 / 315), with its
   base resolved on all paths.
   - Bases that are `pp_wdev_funcs`: exactly the sites above (the `ppTask` one through its hoisted
     base).
   - All others are other globals: `r_modules_funcs_p`, `p_lld_env`, `r_ip_funcs_p`, `p_llm_env`,
     `g_osi_funcs_p`, `rom_phyFuns`, `r_plf_funcs_p`, `phy_param_rom` and MMIO constants.
   - Or `sp`, or pointer arguments / call results inside crypto, SPI-slave, JPEG and BT-controller
     functions. None of those receives the table: see 5.
5. **Escapes** (`tools/escapes.py`, `out/escapes-*.tsv`; `tools/firstuse.py`, `out/firstuse.tsv`).
   Every escape is the table base (offset 0) still live in a spare argument register at an indirect
   call (`jalr`) or tail call (`jr t1`) through a table slot: 90 / 87 / 62.
   - For each one, the call target was resolved to its slot and its flash function (slot map). On
     every CFG path through that function, the escaped register is written before it is read. A call
     made while the register is live is followed into the callee, with the same check (97 pairs).
   - Results:
     - 87 never read.
     - 8 pass only into ROM/libgcc helpers that write the register first or never touch it:
       `memcpy` (a0–a2), `__ctzsi2` (a0), `roundup2` (a0–a1), `ets_backup_dma_copy` (writes a5
       first).
     - 2 are read:
       - `pm_on_data_tx` a1 → `pm_tx_data_process`, where a1 is kept in `s1` and used only in zero
         tests and comparisons, never as a memory base. This is rev0/rev3 ROM `ppMapTxQueue`; ROM
         `ppMapTxQueue` is itself unreachable, since ROM `ppTxPkt` has no caller.
       - `rcGetAmpduSched` a7 → `wifi_assert`'s variadic spill to the stack.
     - Neither reaches a slot load.
   - One escape calls slot +712, which flash sets to 0. ROM `wDev_ProcessFiq` tests it (`beqz`)
     before the call.
   - So the table pointer reaches no code that loads a slot, except the sites in step 3.

## Not covered by this lemma

- **`wDev_IndicateAmpdu`** is ROM-bound: retail binds the ROM copy (`rom.ld` 0x400017c4).
  - Its flash body has no caller even under `C3_ROM_OVERRIDE`: it has no `pp_wdev_funcs` slot, and
    there is no flash referrer.
  - Checks: no relocation names it in any of the 19 archives, and no relocation outside its own
    section (`wdev.o` `.wifirxiram.19`) names that section, its labels or the function.
  - Recorded as open ROM-equivalence debt. It stays partial/candidate, with no proof (coordinator
    ruling).
- **Liveness** of each ROM reader in the override image, and the arguments each passes. These are
  per proof.

## Scope

- Retail ROM images and flash archives as pinned; no memory corruption.
- The CFG walks follow branches, jumps and in-function jump-table labels as the listings give them.
- A function region is a symbol region of `objdump -d`.

## Regenerate

No listings are tracked. Toolchain: ESP-IDF v6.1.1 `riscv32-esp-elf`.

    E=$IDF_TOOLS/esp-rom-elfs/<version>      # esp32c3_rev{0,3,101}_rom.elf
    for r in 0 3 101; do riscv32-esp-elf-objdump -d $E/esp32c3_rev${r}_rom.elf > rom-rev${r}.dis; done
    (mkdir -p x && cd x && riscv32-esp-elf-ar x $IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a wdev.o)
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=wdev_funcs_init x/wdev.o | python3 tools/slotmap.py > slotmap.txt
    for r in 0 3 101; do
      python3 -I tools/tableloads.py rom-rev$r.dis $E/esp32c3_rev${r}_rom.elf > tableloads-rev$r.tsv
      STARTS=tableloads-rev$r.tsv python3 -I tools/scan3x.py rom-rev$r.dis > scan3x-rev$r.tsv
      python3 -I tools/slotbase.py rom-rev$r.dis $E/esp32c3_rev${r}_rom.elf 196,200,216,224,344 --table 3fcdf958 > slotoperands-rev$r.tsv
      python3 tools/escapes.py rom-rev$r.dis $E/esp32c3_rev${r}_rom.elf scan3x-rev$r.tsv slotmap.txt <repo>/oracle/rv32 > escapes-rev$r.tsv
    done
    # firstuse.py: objdump -dr of every esp32c3 archive member (all.dis files), with (function, register)
    # pairs from the escapes files on stdin.

`libpp.a` sha256 `cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`.
