# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_rwble_isr_hack (rwble.o, libbtdm_app.a, wave56).

The BLE core interrupt: in FIFO mode (sdk_cfg_priv_opts[69]) it first handles the
FIFO overflow/underflow bits of the status register 0x60031010, then pops 21-bit
status words from the FIFO 0x600312d8 (count in bits 5..9, status in bits 10..30,
pop by setting bit 0); otherwise it re-reads 0x60031010 until it is 0. Each status
dispatches to the event handlers (r_modules_funcs_p[680] for the scheduler bits, the
error handler chain for bit 8 with the error word 0x60031060, the timer, crypto, sleep
and fine-timer handlers).
MMIO_READ answers the status register and the FIFO from the case's per-address read
lists (one entry per read, in program order; the end of a list reads 0), and the
error word 0x60031060 from the case; other registers keep the family read model.
Domain: status words combining the handled bits (0x81e89, 0x100, 2, 4, 0x40000, 64,
32) and unhandled ones, FIFO counts 0..2, error words with and without bits 21 and
22, log levels 0 and 2."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
STATUS, FIFO, ERR = 0x60031010, 0x600312d8, 0x60031060
PRIV, LOG = 5724, ARENA + 70656


def MMIO_READ(machine, address, n):
    model = getattr(machine, "ret_by_cb", None) or {}
    if "w56_isr" not in model:
        return None
    if address == ERR:
        return model["w56_isr"][2]
    lists = {STATUS: model["w56_isr"][0], FIFO: model["w56_isr"][1]}
    if address in lists:
        seq = lists[address]
        return seq[n] if n < len(seq) else 0
    return None


def fifo_word(count, status):
    return (count << 5) | (status << 10)


def _case(base, status=(), fifo=(), err=0, fifo_mode=0, log=0, handled=0):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[PRIV + 69] = fifo_mode
    overlay = [(LOG, pack("<i", log))]
    model = {"w56_isr": [list(status), list(fifo), err], "ip_slot_2316": handled}
    return (), case_memory(arena, overlay, model)


F = fifo_word
SCENARIOS = [
    dict(status=()),                                  # nothing pending
    dict(status=(0x1,)),                              # scheduler event
    dict(status=(0x80000, 0x800)),                    # two scheduler bits in two passes
    dict(status=(0x2,)), dict(status=(0x4,)), dict(status=(0x40000,)), dict(status=(0x40,)),
    dict(status=(0x20,)), dict(status=(0x10000,)),    # unhandled bit only
    dict(status=(0x100,), handled=0),                 # error, already handled
    dict(status=(0x100,), handled=1, err=0),          # error reported
    dict(status=(0x100,), handled=1, err=0x00600000, log=2),   # error with bits 21 and 22, logged
    dict(status=(0x100,), handled=1, err=0x00200000),
    dict(status=(0x81e89 | 0x100 | 0x46 | 0x40020,), handled=1),  # everything at once
    dict(fifo_mode=1, status=(0,), fifo=()),          # FIFO mode, empty
    dict(fifo_mode=1, status=(0,), fifo=(F(1, 1), F(1, 1))),              # one entry, then empty
    dict(fifo_mode=1, status=(0,), fifo=(F(2, 0), F(2, 0), F(1, 4), F(1, 4))),  # zero status skipped
    dict(fifo_mode=1, status=(0x400001,), fifo=()),   # overflow with a single entry: logged path
    dict(fifo_mode=1, status=(0x400001,), fifo=(), log=2),
    dict(fifo_mode=1, status=(0x400003,), fifo=()),   # overflow with a bad count (assert)
    dict(fifo_mode=1, status=(0x200000,), fifo=(F(3, 1), F(3, 1)), log=2),  # underflow logged
    dict(fifo_mode=1, status=(0x200000,), fifo=(F(3, 1), F(3, 1))),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
