#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Negative control for the vector suite: plant realistic semantic bugs in xtemu, one at a time,
and require run_vectors to report differences for each.  Usage: vector_mutants.py"""
import contextlib, io, sys
import xtemu, run_vectors
from xtemu import Xt, M32, s32, sx

MUTANTS = {
    "mulsh unsigned": ("x_mulsh", lambda self, r, s, t: self.reg(r, (self.reg(s) * self.reg(t)) >> 32)),
    "srai logical": ("x_srai", lambda self, r, t, sa: self.reg(r, self.reg(t) >> sa)),
    "bltui signed": ("x_bltui", lambda self, s, imm, target: target if s32(self.reg(s)) < imm else None),
    "loopgtz unsigned test": ("x_loopgtz", lambda self, s, end: (self._loop(s, end), end if self.reg(s) == 0 else None)[1]),
    "clamps one wide": ("x_clamps", lambda self, r, s, bit: self.reg(r, max(-(1 << bit) - 1, min((1 << bit), s32(self.reg(s)))))),
    "l16si zero-extends": ("x_l16si", lambda self, t, s, imm: self.reg(t, self.load((self.reg(s) + imm) & M32, 2))),
    "nsau off by one": ("x_nsau", lambda self, t, s: self.reg(t, 31 - self.reg(s).bit_length())),
    "rems floors": ("x_rems", lambda self, r, s, t: self.reg(r, s32(self.reg(s)) % s32(self.reg(t)) if self.reg(t) else 0)),
    "ssa8b uses 4*": ("x_ssa8b", lambda self, s: setattr(self, "sar", 32 - (self.reg(s) & 3) * 4)),
    "src shifts left": ("x_src", lambda self, r, s, t: self.reg(r, (self.reg(s) << 32 | self.reg(t)) << self.sar >> 32)),
    "bbs bit not masked": ("x_bbs", lambda self, s, t, target: target if self.reg(s) >> self.reg(t) & 1 else None),
    "ball as bany": ("x_ball", lambda self, s, t, target: target if self.reg(s) & self.reg(t) else None),
    "abs saturates": ("x_abs", lambda self, r, t: self.reg(r, min(abs(s32(self.reg(t))), 0x7FFFFFFF))),
    "addx8 as addx4": ("x_addx8", lambda self, r, s, t: self.reg(r, (self.reg(s) << 2) + self.reg(t))),
    "movgez on zero only": ("x_movgez", lambda self, r, s, t: self.reg(r, self.reg(s)) if self.reg(t) == 0 else None),
}

caught = 0
for label, (name, fn) in MUTANTS.items():
    original = getattr(Xt, name)
    setattr(Xt, name, fn)
    sys.argv = ["run_vectors.py"]
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            run_vectors.main()
        code = 0
    except SystemExit as exit_:
        code = exit_.code
    finally:
        setattr(Xt, name, original)
    first = out.getvalue().splitlines()[0]
    hit = code != 0
    caught += hit
    print(f"{label:24} {'CAUGHT' if hit else 'MISSED'}: {first.split(';')[0].split(': ', 1)[1]}")
print(f"{caught}/{len(MUTANTS)} planted semantic bugs caught")
sys.exit(0 if caught == len(MUTANTS) else 1)
