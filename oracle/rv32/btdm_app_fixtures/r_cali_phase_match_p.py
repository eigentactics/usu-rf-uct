# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_cali_phase_match_p (bt_rw_v9.o, libbtdm_app.a, wave55).

Phase-match calibration: steps the (hi, lo) fields of the radio register 0x600310f8
(bits 8..10 and 4..6) through 0..3 x 0..3, pulsing bit 0, until the match flag (bit
12) reads back set; logs the result when g_bt_plf_log_level > 2.
MMIO_READ models the register as the hardware is used here: a read returns the last
value written, with bit 12 set exactly when the strobe (bit 0) is set and the written
(hi, lo) equal the case's matching pair (or never, for the failure case). It is
state-based, so it does not depend on how many read-modify-writes either build
performs per step.
Domain: matching pairs (0, 0)..(3, 3), no match, log levels 0 and 3."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
REG = 0x600310f8
LOG = ARENA + 68352


def MMIO_READ(machine, address, n):
    if address != REG:
        return None
    model = getattr(machine, "ret_by_cb", None) or {}
    if "w55_match" not in model:
        return None
    v = int.from_bytes(machine.cpu.mem_read(REG, 4), "little") & ~0x1000
    target = model["w55_match"]
    if target is not None and (v & 1) and ((v >> 8) & 7, (v >> 4) & 7) == tuple(target):
        v |= 0x1000
    return v


def _case(base, match, log=0, init=0x00000000):
    args, mem = base[0]
    overlay = [(LOG, pack("<i", log)), (REG, pack("<I", init))]
    return (), case_memory(mem, overlay, {"w55_match": list(match) if match else None, "ets_delay_us": 0})


SCENARIOS = [
    dict(match=(0, 0)), dict(match=(0, 3)), dict(match=(1, 0)), dict(match=(2, 2)),
    dict(match=(3, 3)), dict(match=None), dict(match=None, log=3), dict(match=(1, 2), log=3),
    dict(match=(0, 1), init=0xffffffff),              # register with every other bit set
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
