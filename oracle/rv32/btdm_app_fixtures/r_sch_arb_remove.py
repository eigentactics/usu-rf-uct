# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_sch_arb_remove (sch_arb.o, libbtdm_app.a, wave55).

(element, not_waiting): removes a scheduler arbiter element inside the OS adapter's
critical section. When the element is the active one (sch_arb_env +8) it clears that slot;
otherwise, with not_waiting 0, it looks for the element in the waiting list, and with
not_waiting 1 it returns 0 without touching the list.

bt-cases (2026-12-22): the not_waiting 1 return was reached only by generic cases whose
other arguments no real call site passes (screen (ii) labels them). Every real call site
passes 0 or 1 in a1 and an element in a0 (btdm_caller_args.json). These cases pass an
element that is not the active one with not_waiting 1, and, for contrast, 0 with the
element at the head of the waiting list.
Model (as r_sch_arb_insert.py): elements of 24 bytes at R = 0x427000 + 0x20 k; sch_arb_env
(wave55 LAYOUT 0x412400): +0 waiting head, +4 tail, +8 active element, +12 cancelled list.
Observation: the elements and sch_arb_env (EXTRA_COMPARE).
Domain: not_waiting 0 or 1, an element pointer, the active slot empty or another element."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
SCH_ARB_ENV = ARENA + 74752

EXTRA_COMPARE = ((R, 0x100), (SCH_ARB_ENV, 20))


def E(k):
    return R + 0x20 * k


def elt(nxt=0, clk=200, phase=100, deadline=500, dur=1250, flags=0, prio=5):
    return pack("<IIIIIHBx", nxt, clk, phase, deadline, dur, flags, prio)


SCENARIOS = (  # (not_waiting, active element index or None, waiting list indices)
    (1, None, ()),        # not active, not waiting: returns 0
    (1, 2, (0, 1)),       # another element active; the list is not searched
    (1, 1, ()),
)


def cases(base):
    args, mem = base[0]
    for not_waiting, active, waiting in SCENARIOS:
        env = pack("<IIIII", E(waiting[0]) if waiting else 0, E(waiting[-1]) if waiting else 0,
                   E(active) if active is not None else 0, 0, 0)
        overlay = [(R, bytes(0x100)), (SCH_ARB_ENV, env)]
        for i, k in enumerate(waiting):
            overlay.append((E(k), elt(nxt=E(waiting[i + 1]) if i + 1 < len(waiting) else 0)))
        for k in (0, 1, 2):
            if k not in waiting:
                overlay.append((E(k), elt()))
        yield (E(0), not_waiting), case_memory(mem, overlay, {"w55_now": (100, 0)})
