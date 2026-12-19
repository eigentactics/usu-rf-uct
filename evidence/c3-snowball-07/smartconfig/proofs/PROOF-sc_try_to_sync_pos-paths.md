<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_try_to_sync_pos 0x120 and 0x1be: path invariants

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Archive: the pinned C3 `libsmartconfig.a`
(`sdk/c3-radio-archives.sha256`), member `sc_broadcast.o`. Offsets are from `sc_try_to_sync_pos`.
Approved by review 35 (`../infeasible-review-35/`); the
three text points it raised are folded in below. This is the companion to PROOF-sc_try_to_sync_pos-bounds.md (0x10c, 0x14c). Together they cover all
four of the body's one-way sites. The two arguments here first appeared, unreviewed, in the initial
import's `verify.py` comment; this document checks them against the listing.

## Claim

| Site | Instruction | Outcome claimed unreachable |
|---|---|---|
| 0x120 | `beqz s4,1ba` | fall-through (s4 != 0) |
| 0x1be | `bne s0,a4(=-1),124` | fall-through (s0 == -1) |

Both rest only on the function's own control flow and registers. No input restriction is assumed.
The reaching definitions and predecessors below come from `proofs/tools/cfgq.py`, and the dominator
facts from its `--avoid` mode.

## 0x120: s4 is 0 whenever .L87 runs

- **.L87 (0x11a) is entered only from 0x1b2** (`bne s0,s2,11a`), in .L81.
- **.L81 is entered only through .L93.** Its predecessors (0x102, 0x108, 0x112, 0x118, 0x1a6, 0x1aa)
  all lie in .L93 (0x19e), .L79 (0xfa, entered only from 0x1a0) or .L82. `--avoid 19e 11a 1ac`: with
  0x19e removed, neither 0x11a nor 0x1ac is reachable from the entry, and there is no indirect jump.
- **.L93 has two entries, ruled out by different facts.**
  - **Entry from 0x19a: ruled out by s2, not s4.** On this entry s4 can be 1 (set at 0x6c, then a
    second .L66 pass), so the s4 argument does not apply. What closes it is s2: 0x19a falls through
    only when s2 == −1, s2 is not written between 0x19a and 0x1ae, and 0x1ae `beq s2,-1,1ba` then
    sends this path to .L86, never to .L87.
  - **Entry from 0x202** (`beqz s4,19e`): this path enters with s4 == 0, and the next point covers
    it.
- **s4 doesn't change on the way.** Its only definitions are 0x50 (`li s4,0`) and 0x6c (`li s4,1`),
  and neither lies between 0x202 and 0x120.
- So s4 == 0 at 0x120 on every path that reaches it. The `beqz` is always taken, and the
  fall-through to .L77 never runs from 0x120.

## 0x1be: best_pos is set whenever .L86 runs

- **s0's writers.** The function writes s0 at five places:
  - 0x44 (`li s0,-1`), at entry. It reaches 0x1be only on paths where 0xb8 has not run; the next
    points show those paths do not reach .L86.
  - 0xb8 (`mv s0,t3`), in the update block 0xb2..0xba with `mv ra,a2`. 0xae `bge ra,a2,bc` skips that
    block unless a2 > ra. This is the other definition that reaches 0x1be.
  - 0x78 (`li s0,-1`), which falls straight into `j 1c2` (.L84) and the return.
  - 0x13c (`li s0,-1`) and 0x186 (0), in .L77/.L88, which exit only to .L84.
  The last three cannot reach 0x1be: cfgq's reaching definitions at 0x1be list only 0x44 and 0xb8.
- **s0 ≠ −1 whenever 0xb8 runs.** t3 is 0 at 0x60 and only increases by 8 (0xbc), so it is always a
  multiple of 8. −1 is not, so s0 = t3 ≠ −1 even if t3 wrapped (review 35's stronger form; no input
  bound is needed). In fact t3 cannot wrap: 0x64 keeps t3 < a0, and a0 is `sc_get_data_len`'s return
  (0x1a), which is 8, a value in 1..311 (`bgeu` at its 0x16), or 303. So s0 ≥ 0.
- **ra is the count for the current pass.** ra is reset to 0 at the top of every pass of .L66 (0x62),
  and changes only at 0xba, to a2 > ra ≥ 0. So ra != 0 means the update block ran in the current
  pass, and s0 = t3 ≠ −1 since then (s0 is not reset at 0x62).
- **.L86 (0x1ba) runs only with ra != 0.**
  - Its predecessors are 0x120, 0x1ae and the fall-through from 0x1b8. All three lie in .L81 or
    .L87, which run only after .L93.
  - .L93's entries come from .L74 (0x198, entered only by 0x68 `bnez ra`) and from 0x202 (reached
    from 0xf2 `bnez ra,202`).
  - ra is not written between those tests and 0x1be.
- So s0 ≥ 0 at 0x1be, `bne s0,-1` is always taken, and the fall-through to .L84 never runs from
  there.

## Regenerating

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_broadcast.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_try_to_sync_pos sc_broadcast.o
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_get_data_len sc_esptouch_v2.o
    python3 <repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/cfgq.py sc_broadcast.o sc_try_to_sync_pos \
        1be:s0 120:s4 1b2:s0 68:ra 19e:ra --preds 11a 1ac 19e fa 1ba 124 --avoid 19e 11a 1ac
