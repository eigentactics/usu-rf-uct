<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# `pm_coex_recalculate_wifi_time_slice`: 0x34 one-way, 0x4c/0x50/0x54 unreachable (`force` is always 1)

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. **Approved by review 20**
(`../infeasible-review-20/REVIEW.md`), amended as the reviewer asked: all pinned archives scanned,
a section-based reference scan cited, 0x4c/0x50/0x54 recorded as unreachable, and no reliance on the
link map. No task-priority or sdkconfig assumption.

## Sites

`pm_coex_recalculate_wifi_time_slice` (libpp `pm_coex.o`, sha256 `cc2a0cf5…6333`). The third argument
(`force`) is saved at 0x24 (`mv s1,a2`). `s1` is not written again before 0x34; the only call in
between is the adapter slot at 0x26, and `s1` is callee-saved.

| Site | Instruction | Arm never taken |
|---|---|---|
| 0x34 | `bnez s1,.L38` | fall-through (`force` = 0) |
| 0x4c | `bltu s4,a5,.L36` | both: the instruction is unreachable (no live arm) |
| 0x50 | `bne a5,s4,.L38` | both: unreachable |
| 0x54 | `bltu s3,a4,.L36` | both: unreachable |

0x36–0x56 is the `force` = 0 deadline compare. It is entered only by falling through 0x34; no branch
or jump targets an address in it. So if `force` ≠ 0 on every call, 0x34 always branches, and
0x4c/0x50/0x54 never execute: they have no live arm, not one dead arm.

## Every call passes `force` = 1

1. **Only caller of the body:** `pm_coex_update_wifi_time_slice_state`, through one `R_RISCV_CALL`
   at its +0x12.
   - In all 19 esp32c3 archives under ESP-IDF `components/` (665 members; a superset of the 17
     pins in `sdk/c3-radio-archives.sha256`), no other relocation names it, directly or
     address-taken (review 20 `reviewer/refs-all.txt`, `tools/scan_refs.sh`).
   - A name scan misses a reference through a local label or a section symbol (review 20's control:
     `.word local_body+0x36` was missed). The section-based scan (review 20 `tools/secrefs.py`,
     every relocation whose symbol lies in the body's or the wrapper's section) finds no reference
     from outside those sections except this call.
   - It is not in the C3 `rom.ld` files, and no C3 ROM revision (0, 3, 101) references it.
   - It is not declared in any ESP-IDF header, so it is not public API.
2. **The wrapper passes `a2` through:** `pm_coex_update_wifi_time_slice_state` +0x0–+0x12 saves
   `ra`/`s0`/`s1`/`s2`, moves `a0`→`s0` and `a1`→`s1`, and loads `s2`. Nothing writes `a2` before
   the call at +0x12.
3. **Only caller of the wrapper:** `scan_op_end` (libnet80211 `ieee80211_scan.o`), through one
   `R_RISCV_CALL` at 0x310.
   - The name and section scans above find no other reference (direct, address-taken, local
     label or section symbol) in any of the 19 archives.
   - It is not in `rom.ld`, not referenced by C3 ROM, and not declared in an ESP-IDF header.
4. **The literal:** 0x30c `li a2,1` falls straight through 0x30e `mv a0,s3` to the call at
   0x310/0x314. `.L991` (0x30c) is the label every path to the call enters by. So `a2` = 1 at the
   call.

So `force` = 1 on every execution, and the four sites are one-way by construction.

## Scope

Retail code, default OS adapter (class A), no memory corruption. The oracle already labels
`force` ≠ 1 cases beyond domain (`wave31.py`, "force (a2) != 1: scan_op_end passes 1 through
pm_coex_update_wifi_time_slice_state"); this proof is what that label rests on. The body's other
one-way site, 0xae, is an assert exit (`verify.py`, category (a)) and is not claimed here.

## Regenerate

No listings are tracked. To check the instructions cited:

    riscv32-esp-elf-objdump -dr --no-show-raw-insn <libpp.a member pm_coex.o> \
        --disassemble=pm_coex_recalculate_wifi_time_slice
    riscv32-esp-elf-objdump -dr --no-show-raw-insn <libpp.a member pm_coex.o> \
        --disassemble=pm_coex_update_wifi_time_slice_state
    riscv32-esp-elf-objdump -dr --no-show-raw-insn <libnet80211.a member ieee80211_scan.o> \
        --disassemble=scan_op_end

`libpp.a` sha256 `cc2a0cf532757f799aa1ff12c5dcf5f192988c32ae263050e35df6b8c4b16333`, `libnet80211.a` sha256 `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290` (extract the
member with `ar x libpp.a pm_coex.o`). For the reference scans, run review 20's
`tools/scan_refs.sh` and `tools/secrefs.py` over every esp32c3 archive (`reviewer/allc3.txt`).
