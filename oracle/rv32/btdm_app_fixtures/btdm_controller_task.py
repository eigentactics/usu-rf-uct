# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: btdm_controller_task (arch_main.o, libbtdm_app.a, wave57).

The controller task loop: waits on the controller semaphore (r_osi_funcs_p[52], the
handle at context + 8 of r_plf_funcs_p[248]); drains the scheduler queue
g_rw_schd_queue with r_osi_funcs_p[92] (receive with no wait) and dispatches each
20-byte message (event 2 kernel run, 7 start, 8 stop, 9 enable, 10 disable, 11 TX
power, 13 vendor message), signalling g_rw_init_sem for 7..10; returns 0 when a take
fails. The family stub answers an infinite-wait take with 0, so only hand cases get
past the first take. Model (R = 0x427000): the context at R (+8 semaphore), TX power bytes at
R+0x40. Callee models: the semaphore take answers per call (the last 0 ends the task);
the queue receive copies the case's next message (event, arg, data word) through a1
and returns 1, or returns 0 at a gap in the case's message list (retail passes
&msg = sp-relative and reads msg.event back). Observation: the 20-byte message handed
to r_plf_funcs_p[48] (a0) snapshotted; s_btdm_state (arena) compared as usual.
Domain: the task's event codes and an unknown one, coexistence registration accepted
or refused, log levels 0 and 2."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
CTX, POWER = R, R + 0x40
LOG = ARENA + 68096
EXTRA_COMPARE = ((R, 0x80),)
CALLBACK_MEMORY = {"plf_slot_48": 20}


def _receive(machine, cpu, rv, n, regs):
    model = getattr(machine, "ret_by_cb", None) or {}
    queue = model.get("w57_queue", [])
    item = queue[n] if n < len(queue) else None
    if item is None:
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    event, arg, data = item
    cpu.mem_write(regs[1], bytes([event, arg, 0, 0]) + pack("<I", data) + bytes(12))
    cpu.reg_write(rv.UC_RISCV_REG_A0, 1)


def _take(machine, cpu, rv, n, regs):
    # The wave57 stub answers every infinite-wait take with 0 (so generic cases end);
    # the hand cases (marked by their queue) answer from their list instead.
    model = getattr(machine, "ret_by_cb", None) or {}
    if "w57_queue" in model:
        takes = model.get("w57_takes", [0])
        cpu.reg_write(rv.UC_RISCV_REG_A0, takes[n] if n < len(takes) else 0)


CALLBACK_EFFECTS = {"osi_slot_92": _receive, "osi_slot_52": _take}


def _case(base, queue, takes=(1, 0), coex=0, log=0):
    args, mem = base[0]
    overlay = [(CTX, pack("<III", 0, 0, 0x3fc90000)), (POWER, bytes([3, 7, 1])), (LOG, pack("<i", log))]
    model = {"w57_takes": list(takes), "plf_slot_248": CTX, "osi_slot_180": coex,
             "w57_queue": [None if q is None else list(q) for q in queue]}
    return (), case_memory(mem, overlay, model)


SCENARIOS = [
    dict(queue=[], takes=(0,)),                       # first take fails
    dict(queue=[None]),                               # woken with nothing queued: run once
    dict(queue=[(2, 0, 0), None]),                    # kernel run
    dict(queue=[(7, 0, 0), None]),                    # start
    dict(queue=[(8, 0, 0), None]),                    # stop
    dict(queue=[(9, 0, 0), None]),                    # enable, coex registered
    dict(queue=[(9, 0, 0), None], coex=1, log=2),     # enable, registration refused
    dict(queue=[(9, 0, 0), None], coex=1, log=0),
    dict(queue=[(10, 0, 0), None]),                   # disable
    dict(queue=[(11, 0, POWER), None]),               # TX power
    dict(queue=[(13, 5, 0x1234), None]),              # vendor message
    dict(queue=[(99, 0, 0), None]),                   # unknown event
    dict(queue=[(7, 0, 0), (2, 0, 0), None, (8, 0, 0), None], takes=(1, 1, 0)),  # two wakes
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
