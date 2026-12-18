<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma W: ROM readers of the `pp_wdev_funcs` slots of five libpp bodies

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. **Approved by independent review 23**
(`../infeasible-review-23/REVIEW.md`). It reproduced the five-slot reader set and all 21 load
addresses, and found all 10 planted readers. This version fixes the evidence defects that review
raised:
- the slot map's +0..+12 / +768..+780 entries;
- the unsound first-use tool, replaced by the reviewer's `flashubd.py` results;
- three wording points.

The one-site proofs for `ppEnqueueTxDone`, `ppResortTxAMPDU`, `ppProcTxSecFrame`, `ppAssembleAMPDU` and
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

The addresses are of the slot load (`lw rX,N(table)`). The call follows within 2–5 instructions.
In rev101 `ppTask`, the +200 load jumps (`j`) to a `jalr a5` at 0x40042e26, which it shares with
the path that loads +176. The slot value is used only as that call's target.

No flash code reads the table's contents. In all 19 esp32c3 archives only `wdev_funcs_init` and
`wdev_funcs_deinit` reference `pp_wdev_funcs`:
- `wdev_funcs_init` stores the table pointer;
- `wdev_funcs_deinit` reads the pointer, frees the table and zeroes the pointer.
- One flash function does receive the pointer value as an argument, as step 5 shows: in rev0/rev3,
  `pm_tx_data_process` tests it as a boolean.

The lemma says which ROM code calls each body. Whether a reader is live in the override image, and
what arguments it passes, belong to each one-site proof.

## Method (tools and outputs in this directory)

1. **Slot map** (`tools/slotmap.py`, `out/slotmap.txt`). Built from flash `wdev_funcs_init`, which
   allocates 784 bytes and keeps the table in `a5`. It stores through `a5` and through `a4`/`a3` =
   `a5`+128 / +256 / +384 / +512 / +640, then advances `a5` by 768 (`addi a5,a5,768`) for the last
   four stores.
   - Result: 195 stored slots, 193 of them non-null. +480 and +712 are stored as 0; +672 is never
     stored.
   - It agrees with the earlier audits (172 `ppTxPkt`, 196, 200, 212 `ppMapTxQueue`, 216, 224, 328
     `pm_on_data_tx`, 344, 632 `pm_tbtt_process`) and with review 23's `wfi_table.py`.
   - The first version read the 768 advance as a `%lo` load. It mislabelled +0..+12 and dropped
     +768..+780 (review 23). The fixed tool gives +0 `wDev_ProcessFiq`, +4 `pp_post`, +8
     `rcUpdateTxDone`, +12 `rcUpdateTxDoneAmpdu2`, and +768..+780 `ppCheckTxIdle`,
     `pm_enable_disconnected_sleep_delay_timer`, `pm_scale_listen_interval`, `ppProcessLifeTime`.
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
5. **Escapes** (`tools/escapes.py`, `out/escapes-*.tsv`). Every escape is the table base (offset 0)
   still live in a spare argument register at an indirect call (`jalr`) or tail call (`jr t1`)
   through a table slot: 90 / 87 / 62. Each call target was resolved to its slot and flash function
   (slot map).
   - **Flash side.** I cite review 23's transitive use-before-def check (`flashubd.py`,
     `../infeasible-review-23/reviewer/out/flash-ubd.txt`). It follows direct calls, tail calls and
     switch `jr` at every local label, and reports indirect calls with the register live.
   - My first-use tool stopped at every `jr` and ignored indirect calls, so it is withdrawn
     (review 23).
   - Results:
     - 82 pairs are never read.
     - Indirect calls with the escaped register live go only to callees whose prototypes cannot read
       it, so they are cleared by prototype:
       - osi functions with at most one argument (`_mutex_lock/unlock`, `_free`, `_timer_disarm`,
         `_esp_timer_get_time`, `_wifi_malloc`, `_coex_status_get`,
         `_wifi_pm_sleep_lock_acquire`);
       - the mesh hook `esp_mesh_pm_tx_data_process` → `pm_check_state`, which does not read it;
       - the user gpio-debug callback.
     - The helpers `memcpy`, `__ctzsi2`, ROM `roundup2` and ROM `ets_backup_dma_copy` (which writes
       the register first) never read it.
     - 2 are read:
       - `pm_on_data_tx` a1 (rev0/rev3, from ROM `ppMapTxQueue`) → flash `pm_tx_data_process`. It
         keeps a1 in `s1` and only tests it with `beqz`/compares, never using it as a base. ROM
         `ppMapTxQueue` is referenced only by its trampoline `__call_ppMapTxQueue` (0x400016d8),
         which no ROM code calls and no C3 ld script binds (commented out in eco3/eco7). ROM
         `ppTxPkt` calls the flash `ppMapTxQueue` through slot +212.
       - `wifi_assert` a7: only the va_start spill in `wifi_log`.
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
- Residual assumptions (review 23): ROM and flash callees follow the ABI. They preserve callee-saved
  registers, and a C function does not read argument registers beyond its prototype. The osi and
  gpio-debug implementations are cleared by their declared prototypes.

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
    # flash side: review 23's tools/flashubd.py over the libpp listing (see its REVIEW.md)

`libpp.a` sha256 `cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`.
