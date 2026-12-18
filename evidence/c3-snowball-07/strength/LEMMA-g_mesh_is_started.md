<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Lemma M: `g_mesh_is_started` is 0 for the whole run (ESP-IDF v6.1.1, ESP32-C3)

For independent review. Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18.
Evidence: `mesh_started_scan.py` (reproducible; it needs ESP-IDF v6.1.1 exported and the
esp-rom-elfs package) and its output `mesh-started-scan.json`.

## Claim

The byte `g_mesh_is_started` holds 0 from reset onwards: no code in the pinned ESP32-C3 archives,
in mask ROM (rev0, rev3, rev101) or in ESP-IDF stores to it.

## Facts

1. **Definition and initial value.** It is defined once, in libnet80211 `ieee80211_mesh_quick.o`
   section `.dram1.2`: size 1, initial byte `00` (`definitions` in the JSON). That is initialised
   data, so the image holds 0 at reset.
2. **Archives (all 17 pinned C3 archives).** Every relocation naming the symbol, classified by the
   instruction it relocates (`relocation_kinds`):
   - 29 loads: 28 `lbu` in libpp (`if_hwctrl.o`, `lmac.o`, `pm.o`, `pp.o`, `trc.o`) and one `lbu`
     in libmesh `mesh_parent.o`;
   - 27 upper halves (`lui`);
   - **1 address formation:** libnet80211 `net80211_data_ptr_init`. The address goes only into the
     ROM pointer `g_mesh_is_started_ptr` (0x3fcdf8d8), which is that object's one store relocation.
   - **No store relocation.**
   - Control: `g_mesh_is_root` scanned the same way shows 14 stores (libmesh `mesh_set_type`,
     `mesh_set_parent`, ...). The classifier does detect stores.
3. **The ROM pointer, in archives.** `g_mesh_is_started_ptr` has exactly two relocations, the
   `lui`/store pair in `net80211_data_ptr_init`. No archive code loads the pointer, so nothing in
   the archives writes through it.
4. **The ROM pointer, in mask ROM.** For each ROM ELF, every `lw` of 0x3fcdf8d8 is followed
   forward until the register is redefined, and each use through it is classified:

   | ROM | loads of the pointer | loads through it | stores through it |
   |---|---:|---:|---:|
   | rev0 | 14 | 14 | 0 |
   | rev3 | 14 | 14 | 0 |
   | rev101 | 13 | 13 | 0 |

   - Controls: `g_pm_ptr` (0x3fcdf8f8) shows 9 stores through it in each revision, so the scan
     detects stores through a ROM pointer. `s_fragment_ptr` shows only a load.
   - The scan follows straight-line code only, so it flagged three places where the pointer
     register is still live at a jump. All are in `ppProcTxDone` (rev3 0x4004181c and 0x40041820;
     rev101 0x40043d6a), and I checked each by hand:
     - **rev3:** the jump target 0x4004171a either redefines `a2` (0x40041728) or continues
       without an `(a2)` store. The function's only `(a2)` store, 0x40041804, is in a block entered
       only at 0x400417d8, which first does `lw a2,8(s0)`.
     - **rev101:** from the target 0x40043c9c, every path calls through `jalr` (which clobbers
       `a3`) or redefines `a3` (0x40043cbc, 0x40043d10) before the only `(a3)` store, 0x40043d3a.
   - The pointer itself sits in ROM-reserved RAM; ROM code reads it and never writes it.
5. **ESP-IDF.** No `.c`, `.h`, `.S`, `.cmake`, `.lf` or `.txt` file under `components/` or
   `examples/` names the symbol. The 7 files that match are ROM linker scripts defining
   `g_mesh_is_started_ptr`, for the C3 and other chips.

So no instruction anywhere stores to the byte, and it keeps its initial value 0.

## Sites it settles (retail offsets; each "mesh started" arm is infeasible)

- `pm_allow_tx`: 0x18 `beqz g_mesh_is_started` is always taken. 0x22, 0x2c, 0x30 and 0x38 lie only
  on its fall-through and are never executed in domain. Only 0x4a remains, and it runs both ways.
- `rcReachRetryLimit`: 0x9c (`beqz g_mesh_is_started`) is always taken, so 0xa4 is never executed.
- `pm_tbtt_process`: 0x14e taken. `pm_mesh_set_next_tbtt` returns 0 when `g_mesh_is_started` is 0.
- `lmacSetTxFrame`: 0xa2 and 0xb2.
- The domain audit (`audit-*.md`, `AUDIT.md`) lists the per-site details. Cases that set the byte
  are labelled beyond-domain where the body is under batch 4 (`lmacSetTxFrame` so far).

## What the lemma does not cover

- Writes by DMA or a debugger. They are not code paths, and the domain rulings take the chip as
  running our image.
- An application that defines its own strong symbol. The archive defines the symbol (`D`), so a
  second definition fails to link.
