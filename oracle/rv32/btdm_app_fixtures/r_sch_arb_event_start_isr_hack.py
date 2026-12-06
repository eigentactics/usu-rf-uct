# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_sch_arb_event_start_isr_hack (sch_arb.o, libbtdm_app.a, wave55).

Arbiter event-start interrupt: drops waiting elements whose start has passed (moved to
the cancelled list), then starts every element now due (its start callback at +24),
kicks the kick-delay hook, and finally runs the deferred handler when elements were
cancelled. Elements as in r_sch_arb_insert.py (+0 next, +4 start clock, +8 fine,
+24 start callback); sch_arb_env (LAYOUT 0x412400) +0 head, +4 tail, +8 current,
+12 cancelled list; rwip_prog_delay[0] (LAYOUT 0x412100).
Callee models: r_modules_funcs_p[64] is co_list_pop_front: it unlinks and returns the
head (head = head->next, tail cleared with the last element), modelled exactly so the
body's list walks terminate as on the controller; the clock r_modules_funcs_p[708]
returns a0:a1 (r_sch_arb_insert.py). The start callback points at a recorded stub
(coex_slot_8). CALL_ARGS records a0 of r_ip_funcs_p[1744] (retail `li a0,255`), which
the family's live-argument table omits.
Observation: the elements and sch_arb_env compared.
Domain: clocks below 2^28 around now, fines 0..624, programming delays 0..3."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import r_sch_arb_insert as A

R = A.R
EXTRA_COMPARE = ((R, 0x100), (A.SCH_ARB_ENV, 20))
CALL_ARGS = {"ip_slot_1744": 1}
STUB = 0x2cf64                     # wave55 ADDR_MAP["coex_slot_8"]


def _pop(machine, cpu, rv, n, regs):
    lst = regs[0]
    head = int.from_bytes(cpu.mem_read(lst, 4), "little")
    if head:
        nxt = int.from_bytes(cpu.mem_read(head, 4), "little")
        cpu.mem_write(lst, pack("<I", nxt))
        if nxt == 0:
            cpu.mem_write(lst + 4, bytes(4))
    cpu.reg_write(rv.UC_RISCV_REG_A0, head)


CALLBACK_EFFECTS = {"mod_slot_64": _pop, "mod_slot_708": A._clock}


def elt(k, n, clk, phase=100, cb=True):
    nxt = A.E(k + 1) if k + 1 < n else 0
    return pack("<IIIIIHBxI", nxt, clk, phase, 500, 1250, 0, 5, STUB if cb else 0)


def _case(base, clocks=(), phases=None, cbs=None, now=(100, 300), pdelay=2, kick=0, cancelled=0):
    args, mem = base[0]
    n = len(clocks)
    env = pack("<IIIII", A.E(0) if n else 0, A.E(n - 1) if n else 0, 0, cancelled, 0)
    overlay = [(R, bytes(0x100)), (A.SCH_ARB_ENV, env), (A.PROG_DELAY, bytes([pdelay]))]
    for k, c in enumerate(clocks):
        overlay.append((A.E(k), elt(k, n, c, (phases or [100] * n)[k], (cbs or [True] * n)[k])))
    model = {"w55_now": now, "ble_evt_kick_delay_get": kick, "ip_slot_1716": 0}
    return (), case_memory(mem, overlay, model)


SCENARIOS = [
    dict(),                                           # empty
    dict(clocks=(200,)),                              # future element: kept waiting
    dict(clocks=(50,)),                               # past element: cancelled, deferred
    dict(clocks=(50, 60, 200)),                       # two cancelled, one kept
    dict(clocks=(103,), phases=(100,)),               # due now (edge-1 == now, fine <= now)
    dict(clocks=(103,), phases=(400,)),               # same clock, later fine: kept
    dict(clocks=(102, 103), kick=1),                  # two started, kick-delay hook
    dict(clocks=(103,), cbs=(False,)),                # due without a start callback
    dict(clocks=(101,), phases=(200,)),               # cancel edge equal to now, earlier fine
    dict(clocks=(101,), phases=(300,)),               # cancel edge equal to now, same fine
    dict(clocks=(104,), pdelay=3, now=(100, 600)),    # delay brings the start due
    dict(clocks=(0x0fffffff,), now=(1, 0)),           # wrapped: past
    dict(clocks=(5,), now=(0x0ffffff0, 0)),           # wrapped: future
    dict(cancelled=0x427800),                         # cancelled list already non-empty
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
