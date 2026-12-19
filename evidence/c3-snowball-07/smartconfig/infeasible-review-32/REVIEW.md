<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 32: SnifGlob+20 never holds 2 (libsmartconfig.a, ESP32-C3)

Archive `libsmartconfig.a`, sha256 `ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`.
Member `sc_sniffer.o`, function `esp_smartconfig_stop_local` (offsets from the function start).
The proof under review is `proofs/evidence/c3-snowball-07/smartconfig/proofs/PROOF-snifglob-state.md`.
I wrote my verdicts to `reviewer/verdicts-before-proofs.txt` before reading the proof.

## Verdicts

| Site | Claim | Verdict |
|---|---|---|
| 0x286 `bne a5,a3(=2),35a` | the fall-through (0x28a) is infeasible | **APPROVED** |
| 0x31a `beqz a0,338` | never executes | **APPROVED** |

## Independent method

I extracted the members myself (`reviewer/ex/`) and disassembled them only with `objdump -dr
--disassemble=NAME`. `reviewer/tools/flow.py` is a per-function abstract interpreter over the
objdump CFG. It tracks `hi(SnifGlob+A)` and `&SnifGlob+off` through lui/addi/mv/add and the LO12
relocations. A LO12 relocation replaces the immediate field, so the effective offset is the addend.
The interpreter also tracks `li` constants and joins as a lattice with an explicit TOP. It reports:

- every load or store through a tracked base, with its width and the value stored;
- every escape: a tracked pointer in a0..a7 at a call or tail `jr`, or a tracked pointer stored to
  memory;
- pointer arithmetic with an unknown offset;
- every LO12 site whose base it could not resolve. There were none: all 49 symbol LO12 sites and all
  10 `.LANCHOR1` LO12 sites resolved.

### Aliases and scope

- `SnifGlob` is a GLOBAL OBJECT of 0x20 bytes. It is the only object in `.bss.SnifGlob` (section 65
  of `sc_sniffer.o`). `.LANCHOR1` sits at offset 0 of that section. I resolved every `.LANCHOR*` in
  every member to its section. No other anchor maps to SnifGlob: the other members' `.LANCHOR1`
  labels are their own locals, for example `pAkTrans` and `pETGuideGlob`.
- Relocation types against SnifGlob: 36 HI20 and 49 LO12_I by symbol, in 5 members, plus 7 HI20 and
  10 LO12_I via `.LANCHOR1`. There are no LO12_S, no PCREL and no data-word (R_RISCV_32) pointers to
  it, so no static pointer to SnifGlob exists.
- Twenty-four functions reference it. All were analysed.
- `grep -RlaF SnifGlob` over all of `esp-idf/components`, including the esp_rom ld scripts, hits only
  the per-chip `libsmartconfig.a` files. Positive control: it does find the C3 archive. No `.lf`
  fragment maps libsmartconfig, so the object lands in ordinary `.bss` and starts at 0.

### Writers to +20..+23

Exactly 7 writers, all aligned 32-bit `sw`. There are no byte, halfword or bulk writes.

| Writer | Store | Value (reaching definition) |
|---|---|---|
| sc_airkiss.o `KISS_Find_channel_direct` 0x310 | `sw s6,20(s3)` | 1 (`li s6,1` 0x1e8; .L363 has only predecessor 0x1fa; s6 callee-saved) |
| sc_airkiss.o `KISS_Find_channel_end` 0x14e | `sw s0,20(s2)` | 1 (`li s0,1` 0xb6; .L242 only from 0xf4) |
| sc_broadcast.o `sc_recv_callback_broadcast` 0xb6 | `sw a3,20(a5)` | 3 (`li a3,3` 0xb4) |
| sc_ht40.o `sc_recv_callback_ht40_ctrl` 0xee | `sw a4,20(a5)` | 3 (`li a4,3` 0xec) |
| sc_esptouch.o `TOUCH_Find_sync_ht20` 0x666 | `sw zero,20(s3)` | 0 |
| sc_esptouch.o `TOUCH_Find_sync_ht20_end.constprop.0` 0xb2 | `sw zero,20(s2)` | 0 |
| sc_esptouch.o `TOUCH_Find_sync_ht40` 0x208 | `sw zero,20(s2)` | 0 |

This matches the author's list exactly.

### Escapes, checked by hand

- **broadcast 0x326**: `&SnifGlob` is spilled to `52(sp)`. Its only reload is at 0x3f8, and the reload
  is used only for `lbu 24(a5)` before a5 is overwritten.
- **memcmp (TOUCH_Find_sync_ht20 0x48) and `__lshrdi3` (sc_listen_next_channel 0x44)**: the stale
  pointer is in a5, which neither callee takes as an argument.
- **sc_PackCallback tail calls**: these go to `sc_pack_handle`, `TOUCH_Deal_with` and `KISS_Deal_with`
  with a stale `a4 = &SnifGlob`. I ran a seeded analysis (`SEED=a4`):
  - `sc_pack_handle` and `KISS_Deal_with` overwrite a4 first.
  - `TOUCH_Deal_with` forwards a4 to memcmp (read-only, a0..a2) and tail-calls
    `TOUCH_Find_sync_ht20`. There a4 dies at the memcmp call clobber.
  - No store through it in any of them.

### The stop_local CFG

- s0 = `&SnifGlob`: `lui` at 0x4 and `addi` (`.LANCHOR1`) at 0xa0, held across calls as a callee-saved
  register.
- 0xec `lw a5,20(s0)` is the only definition of a5 that reaches 0x286. a5 is never reloaded.
- 0xee `bnez` (not 0) → 0x1c6 `bne a5,1` → .L52 (0x284). 0x1c6 is the only edge into 0x284.
- Nothing branches into 0x28a..0x358 except the internal 0x31a→0x338. There are no indirect jumps;
  every `jalr` is a call.

### Width and concurrency

SnifGlob is 8-aligned, so +20 is word-aligned. All writes are single aligned `sw` instructions and
the read is a single aligned `lw`, which RV32 performs as one single-copy-atomic access. No
interleaving can produce a torn or transient value, so the value at the load is in {0,1,3}.
Allocation failure doesn't matter, because no writer stores a computed value.

## Controls

All live under `reviewer/controls/`.

1. `mut_broadcast.o` is a copy of `sc_broadcast.o` with the c.li at 0xb4 patched from 0x468d
   (`li a3,3`) to 0x4689 (`li a3,2`). The tool reports `0x00b6 STORE sw off=20 ... value={2} <== WINDOW`.
2. `plant.S` / `plant.o` are synthetic. The tool flags:
   - passing `&SnifGlob` to a helper: ESCAPE-CALL, and the seeded helper reports
     `sw 20(a0) value={2} WINDOW`;
   - a direct LO12_S byte store at +21: WINDOW, width-aware, `value={2}`;
   - a memset over +16..+23: ESCAPE-TAILJR;
   - a stack spill and reload: ESCAPE-STORE.
3. Real-writer recall: the tool finds all 7 real writers with their constants.
4. An earlier version of the tool added the displayed immediate to the relocation addend, which put
   `SnifGlob+0x18` at +48. I caught this by checking broadcast 0x5e8 and fixed it before the final run.
   No window store depended on the bug.

## Comparison with the proof

I agree with its writer table, its values and its CFG argument. Discrepancies, none of which changes
the verdict:

- **Wrong member in the recipe.** The "Regenerating" recipe seeds `sc_pack_handle:sc_sniffer`, but
  `sc_pack_handle` is defined in `sc_esptouch_v2.o` (`nm`: `U` in sc_sniffer.o). As written, that
  seeded scan runs against the wrong `.dis` and cannot have checked the callee. My seeded check of
  `sc_pack_handle` in `sc_esptouch_v2.o` finds no store through a4, so the conclusion holds. The recipe
  should be fixed.
- **Stack spill not mentioned.** The proof does not mention the `52(sp)` spill in
  `sc_recv_callback_broadcast`, and it is unclear whether nvsscan follows stack slots. I checked it by
  hand and it is benign.
- **Width and atomicity asserted, not argued.** The proof says "whatever the order or interleaving"
  but does not state the width/atomicity argument. All writes are aligned `sw` and the read is one
  `lw`, which closes it.
- **Narrower archive search.** The proof searched 17 pinned archives with `nm`. I searched all of
  esp-idf/components (including ROM ld scripts) with `grep -a`. Same result.

## Scope caveat

The infeasibility argument covers every defined write to SnifGlob. It assumes no out-of-bounds write
from another object lands in SnifGlob. Whether one could depends on the whole firmware's
memory-safety and link layout, which is outside the claim. The libsmartconfig static-index scan is
recorded below.

### Static-index scan (incomplete; does not affect the verdict)

I started a scan over every libsmartconfig function for stores into any static object at an
unknown, data-dependent offset (`reviewer/static_index_scan.txt`). I stopped it for time after it
had covered `sc_airkiss.o` and part of `sc_broadcast.o`. It found no hits in that part, but I did
not validate that result with a positive control. The OOB caveat therefore stays open; it is outside
the claim as stated. The verdict does not rely on this scan.
