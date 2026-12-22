<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Proof: `set_rx_gain_cal_iq` 0x23e is one-way

Infeasible-site proof for `tools/infeasible_sites.json` (`set_rx_gain_cal_iq`, site 0x23e).
Original argument: agent/phy-power (2026-12-03). Independently reviewed and re-derived from the
retail object by review 65 (2026-12-21), which approved it; the text below is the reviewer's.

**Site.** libphy.a (sha256 65d3591a…) `phy_rx_cal.o` `.text.set_rx_gain_cal_iq` +0x23e,
`bge a4,s11,.L177` with `a4 = 120` (0x238). Taken means attenuation `s11 <= 120`. The
fall-through 0x242 (`li a5,120`, the clamp) is infeasible: `s11 <= 44` at every execution of
0x23e, for all arguments, all MMIO values (0x60006164 power, 0x6000615c/160), all callee
return values and all stack-table contents.

**Registers.** The loop state lives only in callee-saved registers. These are `s1` (outer
index), `s7` (gain index, sext8), `s2` (attempts, zext8) and `s11` (attenuation, sext16). The
whole body writes `s11` only at 0x134 (`li s11,24`), 0x25c and 0x31a (`srai` after `slli 16`),
and writes `s7` only at 0x12e, 0x234 and the entry spill. Every call in the body (g_phyFuns
slots, `pbus_rx_dco_cal`, `start_tx_tone_step`, `stop_tx_tone`, `phy_printf`,
`get_rfcal_rxiq_data`, `txiq_set_reg`) is a psABI call that preserves s-registers. The only
store through a non-stack pointer is 0x29e `sh a0,0(a2_arg+2*s1)`, which is after the inner
loop and does not involve registers.

**Control flow.**
- **Outer loop:** `s1 = 0` (0x116), then `.L183` sets `s1 = 1` once (0x2a2/0x2fe), then exits.
  For each outer pass, 0x122-0x134 set `s7 = s1 + 2` (2 or 3), `s2 = 4` and `s11 = 24`.
- **Inner loop `.L179`**, with `s3` the power read:
  - `s3 > 0x20000`:
    - if `s7 > 5`, then `s11 += 20` (`.L205`);
    - else `s7 += 1` (`.L204`).
  - `0x4000 <= s3 <= 0x20000`: leave the inner loop (`.L175`).
  - `s3 < 0x4000`:
    - if `s7 > 0`, then `s7 -= 1`;
    - else `s11 -= 20`.
- **Then `.L174`:** compare against 120 (the site), clear a negative 16-bit value to 0,
  `s2 -= 1`, and loop while `s2 != 0`. So there are at most 4 updates per outer pass, and the
  site sees the value after each update.

**Bound.**
- `s11` rises only by +20, and only when `s7 >= 6`. `s7` starts at 2 or 3 and changes by at
  most 1 per attempt.
- From 3, attempts 1-3 can raise `s7` to 6, so only attempt 4 can add 20, giving 44.
- From 2, `s7` reaches 6 only after attempt 4, so no +20 step happens.
- Decrements and the negative-to-0 clear never raise `s11`.

So `s11 ∈ {−16, 4, 24, 44}` (before the clear) at 0x23e, and 44 < 120.

**Entry and callers.** The only reference to `set_rx_gain_cal_iq` in the 16 esp32c3 archives is
`R_RISCV_CALL` from `phy_rx_gain.o` `set_rx_gain_param`+0x178. No relocation targets the
section or local labels from outside. There is no C3 ROM symbol or ld binding (the C2/C6/C61
bindings are other chips), so the body is entered only at 0x0. The bound does not depend on
any input, so it holds for every caller, including any future one.

**Machine check.** `tools/iqexplore.py` interprets the retail disassembly from 0x0, treating
every load, call result and argument as unknown and forking every unknown branch. Results:
3,715 states; 0x242 unreachable; `s11` at 0x23e ∈ {−16, 4, 24, 44}.

**Mutation controls.** Each mutant is a byte patch of the retail object:
- 0x228 `addi t1,s11,20 → 100`: 0x242 becomes reachable (max 124).
- 0x132 `li s2,4 → 8`: 0x242 becomes reachable (max 124).

The checker is therefore sensitive to both the step size and the attempt count
(`control/iqexplore.txt`).

**Domain.** No assumption about calibration data, NVS, init data or concurrency is needed.
Another task cannot touch the registers of this activation. Reviewed: review 65, 2026-12-21.

## Reproduce

The checker reads the pinned object with `riscv32-esp-elf-objdump` at run time; no disassembly is
stored here. Extract `phy_rx_cal.o` from the pinned `libphy.a` (sha256 `65d3591a…202f`), then:

```sh
python3 -I evidence/c3-snowball-08/libphy/tools/iqexplore.py <dir>/phy_rx_cal.o 0x0
```

Expected output (below its header lines) and the two mutants' outputs (byte patches of the retail object, not committed):
`control/iqexplore.txt`. Its object paths are the reviewer's scratch layout.

Comparison with the original review: the 2026-12-03 integrator review re-derived the bound from
the reconstructed C; this review works from the retail object with a mechanical check, and agrees.
