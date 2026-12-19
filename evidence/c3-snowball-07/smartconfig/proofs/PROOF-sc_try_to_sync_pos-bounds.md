<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_try_to_sync_pos 0x10c and 0x14c: loop-bounded counters

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Approved by review 33
(`../infeasible-review-33/`), with the overflow wording corrected below. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_broadcast.o`. Offsets are from `sc_try_to_sync_pos`.

## Claim

| Site | Instruction | Outcome claimed unreachable |
|---|---|---|
| 0x10c | `blt a4,ra,78` (a4 = 8) | taken (ra > 8) |
| 0x14c | `beq a2,t4,1c2` (t4 = s2 + 9) | taken (a2 == s2 + 9) |

Both rest only on the function's own loop structure. No input restriction is assumed: the slot
contents, the arguments and the data length are arbitrary.

## 0x10c: the best match count is at most 8

The reaching definitions below are from review 05's `rd.py`.

- **What `ra` is at 0x10c.** Its only definitions are 0x62 `li ra,0` and 0xba `mv ra,a2`. ra is the
  running maximum of the per-group count a2 (0xae `bge ra,a2` guards the update). No call
  intervenes: the only call, `sc_get_data_len`, is at 0x1a, before the loops.
- **The per-group count.** a2's only definitions in the group loop are 0x8a `li a2,0` (at the start
  of each group) and the increments at 0xa0 and 0xd8. They sit on mutually exclusive paths: 0xa0 is
  on the `s4 != 0` path (0x94) and 0xd8 on the .L69 path. So each iteration of the inner loop .L72
  adds at most 1.
- **The inner loop's length.** .L72 runs with `t5` = 1, 2, … (0x88 `li t5,1`, 0xa4 `addi t5,t5,1`)
  and exits when `t5` reaches 9 (0xaa `bne t5,s7,8c` with s7 = 9 from 0x56), or earlier through 0xd0
  to .L70. That is at most 8 iterations.
- So every a2 is at most 8, and so is ra, and 0x10c `blt 8,ra` is never taken.

## 0x14c: the slot loop exits before a2 can equal s2 + 9

- **Every entry to .L77 (0x124) sets up the loop .L88 afresh.** .L77 has four entries (0xf8, 0x11c,
  0x120, 0x1be). .L88 (0x148) is entered only from that setup (0x144) and its own back-edge (0x196),
  and it exits only to .L84, which returns.
  - a2 = s2 + 1 (0x132), t4 = s2 + 9 (0x138), and s3 = s3₀ + s2 (0x13e).
  - s3₀'s reaching definitions are 0x42 `li s3,8`, 0x1b8 `li s3,8` and 0xb2 `addi s3,t5,-1`.
  - At 0xb2, t5 is in 1..9: .L70 is reached from 0xd0 inside the loop, with t5 ≤ 8, or by the loop
    falling through with t5 = 9. So s3₀ ≤ 8, and s3 ≤ s2 + 8.
- **The loop .L88 (0x148..0x196).**
  - a2 increases by 1 per pass (0x190), from s2 + 1.
  - 0x148 `blt s3,a2,1c2` leaves the loop as soon as a2 > s3.
  - So at 0x14c, a2 ≤ s3 ≤ s2 + 8 < s2 + 9 = t4, and `beq a2,t4` is never taken.
  - Overflow (corrected after review 33). For arbitrary arguments, `s2 + 9` and `s3₀ + s2` can
    wrap: an argument a4 = INT_MAX or INT_MIN+1 gives s2 = a4 − 8 near INT_MAX. The conclusion
    holds either way. If s3 wraps negative, 0x148 exits at once. Otherwise t4 is negative while a2
    stays positive and unwrapped (a2 < a0 ≤ 311, `sc_get_data_len`), so 0x150 exits first.
  - With the real callers the question never arises: `sc_recv_callback_broadcast` passes a4 = −1
    (0x2f4) or `sc_get_group_index`'s u8 (0x5c2), so s2 ≤ 247.

## Not claimed

The other two one-way sites, 0x120 (`beqz s4`; its fall-through needs the second pass) and 0x1be
(`bne s0,-1`; its fall-through needs no group to have matched), depend on the data and are being
searched for cases.

## Regenerating

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_broadcast.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_try_to_sync_pos sc_broadcast.o

Reaching definitions and predecessors (`proofs/tools/cfgq.py`, on review 05's `rd.py`):

    python3 <repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py sc_broadcast.o sc_try_to_sync_pos \
        10c:ra ae:a2 ba:a2 13e:s3 148:s3 148:a2 14c:t4 --preds 124 148
