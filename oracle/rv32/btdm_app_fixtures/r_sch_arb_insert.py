# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_sch_arb_insert (sch_arb.o, libbtdm_app.a, wave55).

Inserts a scheduler arbiter element into sch_arb_env's waiting list. Port of the flash
twin's 20 structured cases (btdm_flash_fixtures.py "r_sch_arb_insert") to this
verifier's model.

Model: elements of 24 bytes (+0 next, +4 start clock, +8 fine, +12 deadline clock,
+16 duration in us, +20 u16 mode in bits 14..15, [22] priority) at R = 0x427000 + 0x20 k;
sch_arb_env (wave55 LAYOUT 0x412400): +0 waiting head, +4 tail, +8 active element,
+12 cancelled list; rwip_prog_delay[0] (LAYOUT 0x412100) the programming delay.
Callee models (CALLBACK_EFFECTS): the clock r_modules_funcs_p[708] returns the coarse
and fine words in a0:a1 (retail uses a1 after the call, `mv` of a1 into the fine
computation; the family stub sets only a0); the conflict check r_ip_funcs_p[1696]
answers each call from the case's list (ret_by_cb).
Observation: the elements and sch_arb_env are compared (EXTRA_COMPARE); the list
primitives r_modules_funcs_p[36]/[72]/[48]/[76] and the cancel notification are
recorded with their arguments by the family stubs.
One direction is infeasible: +0x2e8 (current != active in the mode-0 branch) is reached
only with the current element's priority below the incoming one (+0x2e0), and a
lower-priority element that is not the active one takes the displacement branch first.
Domain: clocks below 2^28, fines below 625, durations 625..400000 us plus the two
labelled assert-guard values, priorities 1..10, modes 0..2, conflict codes 0..5."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
SCH_ARB_ENV = ARENA + 74752
PROG_DELAY = ARENA + 73984

EXTRA_COMPARE = ((R, 0x100), (SCH_ARB_ENV, 20))


def _clock(machine, cpu, rv, n, regs):
    model = getattr(machine, "ret_by_cb", None) or {}
    now = model.get("w55_now", (100, 0))
    cpu.reg_write(rv.UC_RISCV_REG_A0, now[0])
    cpu.reg_write(rv.UC_RISCV_REG_A1, now[1])


CALLBACK_EFFECTS = {"mod_slot_708": _clock}


def E(k):
    return R + 0x20 * k


def elt(nxt=0, clk=200, phase=100, deadline=500, dur=1250, flags=0, prio=5):
    return pack("<IIIIIHBx", nxt, clk, phase, deadline, dur, flags, prio)


def _case(base, element, active=None, waiting=(), extra=None, now=(100, 0), conflicts=None,
          pdelay=2):
    args, mem = base[0]
    env = pack("<IIIII", E(waiting[0]) if waiting else 0, E(waiting[-1]) if waiting else 0,
               E(active) if active is not None else 0, 0, 0)
    overlay = [(R, bytes(0x100)), (E(0), element), (SCH_ARB_ENV, env), (PROG_DELAY, bytes([pdelay]))]
    for k, b in (extra or {}).items():
        overlay.append((E(k), b))
    model = {"w55_now": now, "ip_slot_2144": 0}
    if conflicts is not None:
        model["ip_slot_1696"] = list(conflicts)
    return (E(0),), case_memory(mem, overlay, model)


SCENARIOS = [
    # Assert guards (duration < 625, > 400000, fine >= 625): retail asserts and continues.
    dict(element=elt(dur=100)), dict(element=elt(dur=500000)), dict(element=elt(phase=700)),
    dict(element=elt(clk=50, phase=100, flags=0), now=(100, 0)),              # past, mode 0: reject
    dict(element=elt(clk=103, phase=100, flags=1 << 14), now=(100, 0)),       # same clock, early fine: +1
    dict(element=elt(clk=50, phase=400, flags=1 << 14), now=(100, 0)),        # past, mode 1: moved to now
    dict(element=elt(clk=103, phase=500, flags=0), now=(100, 0)),             # same clock, later fine: kept
    dict(element=elt(clk=200, deadline=201, dur=2500, flags=2 << 14)),        # mode 2 past deadline
    dict(element=elt(clk=200, deadline=150, dur=1250, flags=2 << 14)),        # deadline behind (wrapped)
    dict(element=elt(clk=200, flags=0), active=0),                            # element is active (assert)
    dict(element=elt(clk=200, flags=0), active=2, extra={2: elt(clk=210, prio=3)}, conflicts=[0]),
    dict(element=elt(clk=200, flags=2 << 14, deadline=500), active=2, waiting=(3, 4),
         extra={2: elt(clk=190, prio=3), 3: elt(nxt=E(4), clk=195, prio=3), 4: elt(clk=220, prio=3)},
         conflicts=[5, 5, 0]),                                                # insert after w1
    dict(element=elt(clk=200, flags=0, prio=10), waiting=(3, 4),
         extra={3: elt(nxt=E(4), clk=200, prio=2), 4: elt(clk=202, prio=2)},
         conflicts=[2, 1]),                                                   # displace two
    dict(element=elt(clk=200, phase=100, deadline=205, dur=1250, flags=2 << 14, prio=1), waiting=(3, 4),
         extra={3: elt(nxt=E(4), clk=200, phase=200, dur=700, prio=10), 4: elt(clk=202, phase=0, dur=625, prio=10)},
         conflicts=[2, 2]),                                                   # rescheduled past deadline
    dict(element=elt(clk=200, phase=100, deadline=202, dur=1250, flags=2 << 14, prio=1), waiting=(3,),
         extra={3: elt(clk=200, phase=200, dur=2500, prio=10)}, conflicts=[2]),
    dict(element=elt(clk=200, phase=500, flags=1 << 14, prio=5), waiting=(3, 4),
         extra={3: elt(nxt=E(4), clk=200, phase=0, dur=625, prio=2), 4: elt(clk=202, phase=100, dur=700, prio=10)},
         conflicts=[2, 2]),                                                   # displaced then rescheduled
    dict(element=elt(clk=200, flags=0, prio=2), active=2, extra={2: elt(clk=200, prio=5)}, conflicts=[3]),
    dict(element=elt(clk=200, flags=0, prio=10), waiting=(3,), extra={3: elt(clk=200, prio=10)}, conflicts=[3]),
    dict(element=elt(clk=200, flags=0, prio=10), active=2, extra={2: elt(clk=200, prio=2)}, conflicts=[2]),
    dict(element=elt(clk=200, flags=0, prio=10), active=2, extra={2: elt(clk=200, prio=2)}, conflicts=[3]),
    dict(element=elt(clk=200, flags=0, prio=10), active=2, waiting=(3,),
         extra={2: elt(clk=200, prio=2), 3: elt(clk=220, prio=2)}, conflicts=[4, 0]),
    dict(element=elt(clk=200, flags=0, prio=10), waiting=(3, 4),
         extra={3: elt(nxt=E(4), clk=200, prio=2), 4: elt(clk=230, prio=2)}, conflicts=[2, 0]),  # displace one, end
    dict(element=elt(clk=0x0fffff00, phase=10, flags=1 << 14), now=(0x0ffffff0, 600)),  # clock wrap
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
