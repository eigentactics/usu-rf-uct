#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The known differences between xtemu and the Unicorn engine, pinned down.

Each row is a behaviour where the engines disagree by design or by a limit of one of them.  The
test requires exactly the stated values on each engine, so a change on either side shows up
here.  A body whose observations depend on one of these cannot be graded on both engines; the
harness blocks it, which is the intended outcome.  test_faults.py has the instruction-level row
(s32c1i: one engine has no model, the other refuses it under the reset ATOMCTL).
"""
from uxt_test import *

PS_BASE = 0x60020          # WOE, UM, CALLINC 2: what the harness enters a body with


def main():
    elf = probes()
    got = {engine: {} for engine in ENGINES}
    for engine in ENGINES:
        for probe in ("d_ps", "d_owb", "d_ccount"):
            xt = machine(engine, elf)
            got[engine][probe] = outcome(xt, elf, probe, [], count=2_000_000) + (xt.spills,)
    x, u = got["xtemu"], got["unicorn"]
    check(x["d_ps"][:2] == u["d_ps"][:2] == ("value", PS_BASE),
          f"PS read with no window exception before it: {PS_BASE:#x} on both engines")
    owb = u["d_owb"][1] >> 8 & 15 if u["d_owb"][0] == "value" else None
    check(x["d_owb"][0] == u["d_owb"][0] == "value" and x["d_owb"][1] & 0xF00 == 0 and u["d_owb"][1] & ~0xF00 == x["d_owb"][1]
          and owb and x["d_owb"][2] == u["d_owb"][2] > 0,
          f"DIFFERENCE, PS.OWB after window exceptions ({u['d_owb'][2]} overflows on both): Unicorn reads {u['d_owb'][1]:#x} "
          f"(OWB = {owb}, the window base of the last exception, as the chip sets it); xtemu reads {x['d_owb'][1]:#x} "
          f"(its spills are not exceptions and leave PS alone).  A body that stores or passes on a PS value read after an "
          f"overflow or underflow differs between the engines.")
    check(x["d_ccount"][:2] == ("value", 3) and u["d_ccount"][:2] == ("value", 0),
          f"DIFFERENCE, CCOUNT: xtemu advances it by one per instruction (its convention): 3 over three instructions; "
          f"the Unicorn engine does not advance it: {u['d_ccount'][1]}.  Neither is the chip's clock.")
    finish()


if __name__ == "__main__":
    main()
