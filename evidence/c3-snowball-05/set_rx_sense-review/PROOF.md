<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Infeasibility proof (approved, infeasible-review-04): set_rx_sense 0x1cc and 0x206 (C3 snowball 05)

Body: libphy.a (65d3591a) set_rx_sense. The disassembly is not committed (retail code stays out of
the repository, like the data bytes); regenerate it with
`riscv32-esp-elf-objdump -d --no-show-raw-insn $IDF_PATH/components/esp_phy/lib/esp32c3/libphy.a --disassemble=set_rx_sense`. Both proofs are path-correlation arguments inside the body; they need no domain
assumption about the input or the read_hw_noisefloor result.

Register facts (from the listing):
- s0 is written once, `mv s0,a0` at +0x6 (the argument), then only restored at +0x224 in the
  epilogue, after both sites. So s0 at both sites is the argument; call it x.
- a5 = level is set at +0x34 (`srli a5,a5,0x10`); nothing writes a5 in +0x36..+0xb4, in the
  out-of-line blocks +0x13e..+0x1a2, or in +0x1a4..+0x1c8.
- a4 = signed_sense is set at +0x2a/+0x32 (setup); its other writes are at +0x126/+0x12e/+0x132
  (block +0x11e, 0x206's taken target) and +0x210/+0x214/+0x218 (block +0x208, 0x202's taken
  target), all after the sites. Nothing writes a4 on any path from +0x32 to +0x202.
- The body has no indirect jump, and no relocation outside it targets a label inside it (only its
  entry is referenced), so the predecessor sets below are complete.

## 0x1cc `bnez s0,e0` (one-way: the taken arm never runs)

Block +0x1a4 (.L59) has exactly two predecessors: `bgeu a3,a5,1a4` at +0xb0 (taken when
level <= 654) and `beqz s0,1a4` at +0xb4 (taken when x == 0). The instruction before it, +0x1a2,
is `j 186`, so there is no fall-through into it. +0x1a4..+0x1c4 write only a1, a2, a3. At +0x1c8,
`bgeu a3,a5,1ce` with a3 = 680 skips 0x1cc whenever level <= 680; so 0x1cc runs only with
level > 680, which rules out the +0xb0 predecessor (level <= 654). Hence 0x1cc runs only on the
+0xb4 path, where x == 0, and `bnez s0` is never taken.

## 0x206 `bnez s0,11e` (one-way: the taken arm never runs)

Block +0x1ee (.L66) has three predecessors: `blt a4,a5,1ee` at +0x100 (a5 = -1: signed_sense < -1),
the fall-through from +0x1ea `bge a4,a5,22a` (a5 = -1: falls through when signed_sense < -1), and
`beqz s0,1ee` at +0x22a (x == 0). +0x1ee..+0x1fe write only a3 and a5. At +0x202
`bge a5,a4,208` with a5 = 32 skips 0x206 whenever signed_sense <= 32, which every path with
signed_sense < -1 satisfies. So 0x206 runs only on the +0x22a path, where x == 0, and `bnez s0` is
never taken.

Regenerated pool (case_search seed 2, oracle/case-manifest.json): 18/20 sites both ways; the two
remaining one-way sites are exactly these (regress.py, set_rx_sense accepted).
