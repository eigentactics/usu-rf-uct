<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review: one-way sites in set_rx_sense (0x1cc, 0x206)

Verdicts: **0x1cc APPROVE**, **0x206 APPROVE**. Written before reading the proof
(`reviewer/verdicts-before-proofs.txt`).

## Inputs
- Archive `~/esp/esp-idf/components/esp_phy/lib/esp32c3/libphy.a`,
  sha256 `65d3591af8d982c6497a6b083dafce8a10f7c7beb86dde9735cece4d0a69202f` (matches
  `analysis/c3-radio-archives.sha256`).
- Member `phy_feature.o` (sha256 `f9b7f152…2b35b78`), section `.text.set_rx_sense`, size 0x22e,
  `set_rx_sense` FUNC at 0, size 558.
- `riscv32-esp-elf-objdump -dr --disassemble=set_rx_sense` -> `reviewer/set_rx_sense.dis`.
- All 24 branch and jump targets were resolved from `.rela.text.set_rx_sense` (R_RISCV_BRANCH,
  RVC_BRANCH and RVC_JUMP to `.L*` local symbols in section 32). Symbol values match the displayed targets.
  No other relocation section in the object refers to `.text.set_rx_sense` or its `.L` labels. That rules out
  jump tables and outside entry points.

## Register facts
- s0 has two writes: `mv s0,a0` at 0x6 and `lw s0,8(sp)` at 0x224 in the epilogue, which goes
  straight to `ret`. The `sw s0` at 0x2 is a store. The only call is `read_hw_noisefloor` at
  0x8/0xc, which happens before 0x6 matters and preserves callee-saved s0. The other indirect transfer is
  `ret` at 0x228, so no computed branch adds a predecessor.
- a5 (16-bit "level") is set at 0x34. a4 (sign-extended 16-bit "sense") is set at 0x32. Neither site
  needs either value traced back further: each relevant guard compares the register directly.
  The only requirement is that the register is unchanged between the predecessor's guard and the site's
  guard. The checks below confirm that.

## CFG (block start: successors)
```
0x000 -> 0x03e (bge 32,a4) | 0x03a
0x03a -> 0x13e (s0!=0)     | 0x03e
0x03e -> 0x05c (bge 12,a4) | 0x05a
0x05a -> 0x152 (s0!=0)     | 0x05c
0x05c -> 0x07a (bge 2,a4)  | 0x078
0x078 -> 0x168 (s0!=0)     | 0x07a
0x07a -> 0x19e (680<a5 u)  | 0x098
0x098 -> 0x1a4 (a5<=654 u) | 0x0b4
0x0b4 -> 0x1a4 (s0==0)     | 0x0b6
0x0b6 -> 0x1ce (a5<=680 u) | 0x0e0
0x0e0 -> 0x1ee (a4<-1)     | 0x104
0x104 -> 0x208 (a4<=32)    | 0x11e
0x11e -> 0x222
0x13e -> 0x152 (fall)
0x152 -> 0x168 (fall)
0x168 -> 0x098 (a5<=680 u) | 0x186
0x186 -> 0x0b4
0x19e -> 0x098 (s0==0)     | 0x1a2 -> 0x186
0x1a4 -> 0x1ce (a5<=680 u) | 0x1cc -> 0x0e0 (s0!=0) | 0x1ce   [SITE 1]
0x1ce -> 0x22a (a4>=-1)    | 0x1ee
0x1ee -> 0x208 (a4<=32)    | 0x206 -> 0x11e (s0!=0) | 0x208   [SITE 2]
0x208 -> 0x222
0x222 epilogue/ret
0x22a -> 0x1ee (s0==0)     | 0x22c -> 0x104
```

## Site 0x1cc (`c.bnez s0,.L68`)
- The predecessors of the 0x1a4 block are 0xb0 `bgeu a3(=654),a5`, taken iff a5 <= 654, and 0xb4
  `c.beqz s0`, taken iff s0 == 0. Nothing falls through into 0x1a4 because 0x1a2 is `c.j .L62`.
  No other relocation targets `.L59`.
- 0x1a4..0x1c4 write only a1, a2 and a3, so a5 is unchanged. At 0x1c8, `bgeu a3(=680),a5` jumps over
  0x1cc whenever a5 <= 680.
- From 0xb0, a5 <= 654 < 680, so the branch skips 0x1cc. From 0xb4, s0 == 0 and s0 is not written
  afterwards. 0x1cc is therefore reached only with s0 == 0, and its taken arm (to 0xe0) can never run.

## Site 0x206 (`c.bnez s0,.L73`)
- The predecessors of the 0x1ee block are:
  - 0x100 `blt a4,a5(=-1)`, taken iff a4 < -1;
  - the fall-through from 0x1ea `bge a4,a5(=-1)`, which falls through iff a4 < -1;
  - 0x22a `c.beqz s0`, taken iff s0 == 0.
- 0x1ee..0x1fe write only a3 and a5, so a4 is unchanged. At 0x202, signed `bge a5(=32),a4` jumps over
  0x206 whenever a4 <= 32.
- The first two predecessors give a4 <= -2, so the branch skips 0x206. The third gives s0 == 0. The taken arm
  (to 0x11e) can never run.

## Comparison with the author's proof (`proofs/README.md`)
The conclusions and predecessor sets match mine for both sites. The block-local write sets and comparison
constants also match. I found no error that affects the conclusions. Minor points:
1. The proof cites `set_rx_sense.asm` as its disassembly. That file does not exist in `proofs/`,
   so the cited artefact is missing. Its listing still agrees with my disassembly.
2. "Nothing writes a5 in +0x36..+0xb4" leaves out the out-of-line blocks 0x13e..0x1a2 (.L51,
   .L54, .L57, .L62, .L58). Those blocks are also on paths to 0xb0/0xb4, and they do not write a5:
   0x18e only reads it. The claim is true, but the stated range does not cover every path. It also does not matter,
   because the proof only needs a5 to be unchanged between 0xb0 and 0x1c8.
3. The a4 write list names +0x126 and +0x210. It omits the second writes in those blocks, at
   +0x132 and +0x214, and the earlier +0x2a (slli). This is harmless because those blocks come after the sites.
   The global claim "nothing writes a4 from +0x32 to +0x202" is stronger than the proof needs.
   The guards at 0x100 and 0x1ea compare a4 directly.
4. The proof does not say that it checked for indirect jumps, jump tables or other relocation sections
   referring to the body. I checked: there are none besides the call and `ret`.
5. Short hash "65d3591a" matches the pinned archive.
