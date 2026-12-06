# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand-written libbttestmode (wave53) cases, one module per function.

A module `bttm_cases/<function>.py` defines `cases(base)`, a generator of (args, memory)
cases built from the family's generic cases `base` (case_families/wave53.py).  targets.py
appends them after the generic and searched (btdm_cases/) cases, so the base indices the
searched cases refer to are unchanged.  Each module's docstring names the gap it closes
and why its inputs are in the body's domain (what the bench host or the controller
really supplies)."""
import importlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def cases(name, base):
    if not (HERE / f"{name}.py").is_file():
        return
    yield from importlib.import_module(f"bttm_cases.{name}").cases(base)


def with_writes(memory, writes, ret_by_cb=None, overlay=(), fill_by_cb=None, mmio_reads=None):
    """A copy of a base case's arena bytes with (arena offset, bytes) writes applied."""
    from targets import CaseMemory
    m = bytearray(memory)
    for off, data in writes:
        m[off:off + len(data)] = data
    m = CaseMemory(bytes(m))
    if ret_by_cb:
        m.ret_by_cb = ret_by_cb
    if overlay:
        m.overlay = tuple(overlay)
    if fill_by_cb:
        m.fill_by_cb = fill_by_cb
    if mmio_reads:
        m.mmio_reads = mmio_reads
    return m


PRBS9_ADDR = 0x410000  # ARENA + wave53_callbacks.LAYOUT["PRBS9"] offset


def prbs9_bytes():
    """The 1028-byte pattern prbs9_gen writes (x^9 + x^5 + 1 from state 0x1ff, bits LSB
    first; targets/esp32c3/baseline/main/rate_helpers/prbs9_gen.c).  The fixture's prbs9_gen stub writes
    nothing, so without it the bodies that copy PRBS9 into the exchange memory copied
    zeros onto zeros and a wrong copy loop went unseen."""
    out, state = bytearray(), 0xffff
    for _ in range(1028 // 4):
        word = 0
        for bit in range(32):
            state = ((state << 1) | (((state >> 8) ^ (state >> 4)) & 1)) & 0xffffffff
            word |= ((state >> 9) & 1) << bit
        out += word.to_bytes(4, "little")
    return bytes(out)
