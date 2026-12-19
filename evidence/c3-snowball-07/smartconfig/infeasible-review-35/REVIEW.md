<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 35: sc_try_to_sync_pos 0x120 and 0x1be (path invariants)

Reviewer: independent subagent, 2026-12-19. Archive `libsmartconfig.a` sha256 `ed4b637c1cbe…` (checked),
member `sc_broadcast.o` extracted by the reviewer (`reviewer/x/`), section `.text.sc_try_to_sync_pos` (520 B).
Sites 0x10c and 0x14c (approved by review 33) were not reviewed.

## Verdicts

| Site | Outcome claimed unreachable | Verdict |
|---|---|---|
| 0x120 `beqz s4,1ba` | fall-through (s4 != 0) | APPROVED |
| 0x1be `bne s0,a4(=-1),124` | fall-through (s0 == -1) | APPROVED |

## Method (done before reading the proof; see reviewer/verdicts-before-proofs.txt)

1. Disassembled with `riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=sc_try_to_sync_pos`
   (`reviewer/dis.txt`). Built the CFG by hand. Checked all 43 R_RISCV_BRANCH/RVC_JUMP relocations
   against the `.Lnn` symbol values in section 9: every target matches. The only relocations from other
   sections into this one are two R_RISCV_CALLs at +0 from `sc_recv_callback_broadcast`. There are no
   indirect jumps. The calls are at 0x1a (`sc_get_data_len`, before any tracked definition) and at 0x1e0
   (`memset`, in the exit block .L84). Both are psABI calls, so s0, s2 and s4 are preserved.
2. **0x120.** It has one predecessor, 0x11c (fall-through). .L87 is entered only from 0x1b2, and 0x1b2
   only by falling through 0x1ae (s2 != -1). .L81 is entered only from .L93/.L79/.L82, and those regions
   are entered only through .L93 (0x19e). .L93 has two entries:
   - From 0x19a falling through, s2 == -1, and nothing writes s2 before 0x1ae. That branch is then taken
     to .L86, so this entry never reaches 0x1b2. On this entry s4 can be 1 (set at 0x6c, then a second
     .L66 pass), so the s2 fact is what kills it.
   - From 0x202 with the branch taken, s4 == 0. No s4 write lies on any path from there to 0x120.
3. **0x1be.** .L86 has three predecessors (0x120, 0x1ae and 0x1b8), and all of them lie past .L93. Both
   entries to .L93 test `bnez ra`, at 0x68 and 0xf2. Inside the loop, ra is written only at 0x62 (`li 0`)
   and at 0xba (`mv ra,a2`). 0xba is in the same basic block as 0xb8 `mv s0,t3`. So ra != 0 implies s0 = t3
   from the current pass. s0 has other writers:
   - 0x44 (-1) is overwritten by 0xb8 on these paths.
   - 0x78 (-1) leads only to the exit.
   - 0x13c (-1) and 0x186 (0) are in .L77/.L88, which only exits.
   t3 = 8k, so s0 is never -1 even if it wrapped. No input-domain assumption is needed. Separately,
   a0 = sc_get_data_len ∈ [1,311] was confirmed: it returns 8 when encode_len is 0, encode_len when
   encode_len ≤ 311 unsigned, and 303 otherwise.
4. Domain rules: neither argument uses a fault, allocation or timing premise. Concurrency cannot change
   callee-saved registers. Any a4 is covered, including -1, and so is any a0.

## Tools and controls

- `reviewer/tools/absint.py` (written by the reviewer) parses the listing and explores a finite product
  abstraction over s0, s2 ∈ {-1, ≠-1}, s4 ∈ {0, 1} and ra ∈ {0, ≠0}, refining facts along branch edges. On
  the retail listing it reports both fall-throughs as never taken, while every other edge it was asked
  about is reachable.
- I also ran the author's `cfgq.py` with the bundled rd.py; output is in `reviewer/cfgq-output.txt`. Its
  predecessor and reaching-definition sets match my hand CFG. `--avoid 0xba` shows that 0xba does not
  syntactically dominate 0x1be or 0x120, so the 0x1be argument is path-sensitive, through the ra != 0
  guard. `--avoid 19e` confirms that .L93 dominates 0x11a and 0x1ac.
- Mutation controls are in `reviewer/controls/results.txt`:
  - M1: `li s4,1` at 0x1aa. 0x120 fall-through becomes REACHABLE.
  - M2: 0x74 retargeted into .L81. 0x120 fall-through becomes REACHABLE.
  - M3: 0x68 inverted to `beqz ra`. 0x1be fall-through becomes REACHABLE.
  - M4: `li s0,-1` at 0x1a4. 0x1be fall-through becomes REACHABLE.
  - M5: neutral `li a5,11`. Both sites stay unreachable.
  - M6: `li s4,1` at 0x1a4. The tool flags it, but by hand it is infeasible, because that path has
    ra == 1 and 0x11c is taken. The abstraction over-approximates, which is sound but imprecise.

## Comparison with PROOF-sc_try_to_sync_pos-paths.md

The conclusions agree, and the proof's facts match the listing. The proof covers the 0x19a entry to .L93
through s2 == -1; the claim summary in the review brief omitted it. Two minor differences, neither of
which is a disagreement:
- The proof bounds t3 ≥ 0 using a0 ∈ [1,311], which was verified. The multiple-of-8 argument makes that
  premise unnecessary.
- The proof says only 0x44 and 0xb8 reach 0x1be. That is correct as a reaching-definitions statement.
  The other writers (0x78, 0x13c, 0x186) are unlisted, but they cannot reach.
