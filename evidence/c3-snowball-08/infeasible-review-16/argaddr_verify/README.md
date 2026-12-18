<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# argaddr_verify v4: pointer-argument NULL tests (libmesh)

This is v3, reviewed in infeasible-review-16 (`../REVIEW.md`), plus that review's fixes:
1. A jump to the body's own entry counts as a call site (self tail jump). It was dropped as a "self
   loop", so the re-entry argument was never checked.
2. A body that takes its own address (HI20/LO12/R32 at offset 0 from inside its section) counts as
   address-taken. The same-section exemption is gone.
3. Absolute symbols (`ndx ABS`) are not defined addresses, in both the member's own symbol table and
   the cross-archive definition table.
4. A jump to a named (non-`.L`) label inside the function being analysed is an intra-function edge (a
   loop back edge), not a tail-call exit.
5. The site must be `beqz`/`bnez`. Any other instruction is rejected at C1.

Still not checked, as the review notes: callers in ESP-IDF sources, linker scripts or ROM, and
ADD32/SUB32 relative jump tables. Its output is supporting evidence for libmesh sites only, never
sole evidence.

`rd.py` is review-05's reaching-definitions analysis, unmodified. argaddr_verify wraps it.

## Controls

`controls/` holds the assembly sources and expected outputs:
- `ctl.S`: 18 author controls. `t_neg_redef`'s site was corrected from 0x4 (the `li`) to 0x2 (the
  `bnez`). It is still rejected at C1, now for its intended reason.
- `x1.S`/`x2.S`: review-08's controls.
- `g1.S`/`g2.S`: review-16's gap controls. v3 accepted all five; v4 rejects each, at C4 (g1), C5
  (g2), C1 (g3, g4) and C2 (g5).

Rebuild and rerun with:

    as=riscv32-esp-elf-as; ar=riscv32-esp-elf-ar; D=$(mktemp -d)
    for f in ctl x1 x2 g1 g2; do $as -march=rv32imc -mno-relax -o $D/$f.o controls/$f.S; done
    $ar rc $D/ctl.a $D/ctl.o; $ar rc $D/x.a $D/x1.o $D/x2.o; $ar rc $D/gaps.a $D/g1.o $D/g2.o
    python3 argaddr_verify.py - - controls/sites.json   OUT --archives $D/ctl.a
    python3 argaddr_verify.py - - controls/x-sites.json OUT --archives $D/x.a
    python3 argaddr_verify.py - - controls/g-sites.json OUT --archives $D/gaps.a

## Real archives

`all-params-v4-summary.json` covers `--all-params` over the 247 libmesh pointer-test sites, with the
17 ledger-pinned archives (sha256 checked). v4 accepts exactly v3's 67 sites, the earlier approvals.
On the ten sites of this batch it gives what PROOFS.md states: 8-10 are CANDIDATE, and 1-7 are
rejected at the step the hand proof covers.
