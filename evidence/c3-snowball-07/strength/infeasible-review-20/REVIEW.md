<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review: `pm_coex_recalculate_wifi_time_slice` 0x34/0x4c/0x50/0x54 (force always 1)

Reviewer: independent reviewer, infeasible-review-20, 2026-12-18. I did the independent pass first
(`reviewer/verdicts-before-proofs.txt`, written before I opened `proofs/`). Then I compared it with
`proofs/evidence/c3-snowball-07/strength/forceflag/PROOF-force.md`.

## Verdict

All four sites are **approved**. None are rejected.

| Site | Instruction | Dead | Live |
|---|---|---|---|
| 0x34 | `c.bnez s1,.L38` (0x58) | fall-through to 0x36 | taken |
| 0x4c | `bltu s4,a5,.L36` | both arms (unreachable) | none |
| 0x50 | `bne a5,s4,.L38` | both arms (unreachable) | none |
| 0x54 | `bltu s3,a4,.L36` | both arms (unreachable) | none |

## What I checked independently

- **Pins:** I checked all 17 archives in `analysis/c3-radio-archives.sha256` with `sha256sum -c`,
  and all of them are OK.
- **Archives scanned:** all 19 esp32c3 `.a` files under `components/`, 665 members in total
  (including the 21 `.obj` members in `libopenthread_br.a`). No archive has duplicate member names,
  so `ar x` is lossless.
- **References by name:** `reviewer/tools/scan_refs.sh` lists every relocation (any type, any
  section) whose symbol is either function name or its section symbol, plus every symbol-table entry.
  Results are in `reviewer/refs-all.txt`.
  - The body is referenced once: `R_RISCV_CALL` at `pm_coex.o`
    `.text.pm_coex_update_wifi_time_slice_state+0x12`.
  - The wrapper is referenced once: `R_RISCV_CALL` at `libnet80211.a` `ieee80211_scan.o`
    `.text.scan_op_end+0x310`.
  - Each function has exactly one `FUNC` symbol, and there are no aliases.
- **References by section:** `reviewer/tools/secrefs.py` flags every relocation whose symbol lies
  in the body's or wrapper's section, including local labels and section symbols. Across all 665
  members, the only hits from outside those sections are the call at +0x12. The rest are intra-function
  branches.
- **a2 tracking:**
  - Wrapper 0x0–0x12 is `addi sp`, `sw ra/s0/s1/s2`, `mv s0,a0`, `mv s1,a1`, `lui s2`. Nothing
    writes `a2`, and the first label is at 0x3e.
  - In `scan_op_end`, 0x30c (`.L991`, the target of 0x304) is `li a2,1`, then 0x30e `mv a0,s3`,
    then the call at 0x310. The only branch target in 0x30c–0x318 is 0x30c itself.
  - In the body, `s1 = a2` at 0x24. The only call before 0x34 is osi+400. I confirmed this slot is
    `_coex_status_get` with `offsetof` on `wifi_osi_funcs_t` under `CONFIG_IDF_TARGET_ESP32C3`.
    It is a psABI C function, so `s1` is preserved across it.
- **Block entry:**
  - [0x36, 0x58) has no symbol. Every branch relocation in the body targets 0x58, 0xd2, 0xd4,
    0x120, 0x186, 0x1b4 or 0x1b8.
  - There is no jump table. The only indirect transfers are the osi calls, which return to the next
    instruction, and the tail call at 0x1b2.
  - So the block is entered only by falling through 0x34.
- **ROM and link:**
  - No `pm_coex*` or `scan_op_end` symbol appears in the rev0/rev3/rev101 ROM ELFs, and neither
    function name occurs as a string in them.
  - There are no bindings in `esp_rom/esp32c3/ld/*.ld`.
  - No `--wrap`, `defsym` or `PROVIDE` under `components/` or `tools/` names either function. The
    only textual hit is `esp32s31.rom.pp.ld`, which is a different chip.
  - Without an address-taking relocation, no RAM slot can carry either address to ROM or to a
    callback table.
- **Domain:**
  - `force` is an immediate in a register at the only call site.
  - Peer frames, concurrency and the public API cannot change it.
  - Neither function is declared in an ESP-IDF header.

## Control

- **Planted caller and address takes:** `reviewer/control/planted.o` was added to a copy of
  `libnet80211.a`. It contains a `li a2,0; call pm_coex_update_wifi_time_slice_state`, a `.word`
  data slot holding the body's address, and a `%hi/%lo` address take. `scan_refs.sh` flagged all
  three (`R_RISCV_CALL_PLT`, `R_RISCV_32`, `HI20`/`LO12_I`), and the disassembly shows the `li a2,0`.
  See `reviewer/control/control-scan.txt`.
- **Planted local-label reference:** `reviewer/control/planted2.o` contains
  `.word local_body+0x36` into a section named `.text.pm_coex_recalculate_wifi_time_slice`. The
  name-grep scan **missed** it. `secrefs.py` flags it as EXTERNAL, which is why both tools were run
  in the final sweep. This is also the gap in the author's stated scan method (see below).

## Comparison with PROOF-force.md

The proof's conclusion agrees with mine on every site. I disagree with how some of it is stated or
scoped, but none of these points changes a verdict:

1. **Archive count.** The proof scans "14 retail archives", but the pin list has 17. My sweep covered
   all 19 esp32c3 archives and found no extra references.
2. **Scan method.** The proof greps relocations for the two symbol names. My control shows that
   method misses a reference through a local label or a section symbol in the defining section. It
   holds here only because `secrefs.py` finds no such reference. The proof should cite a
   section-based scan.
3. **"One-way" wording.** 0x4c, 0x50 and 0x54 are unreachable, not one-way, so neither arm ever
   executes. The proof's table says this ("both arms count only when 0x34 falls through"), but the
   heading calls all four sites "one-way". The ledger should record zero live arms for these three,
   not one dead arm.
4. **Link map.** The proof relies on the retail link map's cross-reference table. I did not
   reproduce that. My relocation and ROM evidence is enough without it.
5. **Scope.** "Default OS adapter, no memory corruption" is consistent with the domain. I also
   confirmed the identity of osi slot 400, which the proof leaves unnamed.
