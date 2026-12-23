# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_adv_ext_pkt_prepare (lld_adv.o, libbtdm_app.a, wave54).

(activity, index, pdu kind, a3, a4, a5, a6, a7; stack words 0..4): builds one extended
advertising descriptor. a4, a5 and a6 select the AdvA, TargetA and ADI header fields
(6, 6 and 2 bytes), a7 the 3-byte chaining pointer field; with the payload length at stack word 4
(a halfword through a pointer) the header no longer fits 254 bytes, and without that field the
body adds one and marks the packet chained.

bt-cases (2026-12-22): the chaining-field arms (a7 non-zero) were reached only by generic cases
whose other arguments no real call site passes (screen (ii) labels them). One real call
site passes kind 7, a4 = 0, a5 = 0, a6 = 1, a7 = 1 (btdm_caller_args.json; a3 is
unconstrained there). These cases are generic case 1 (activity 1) with those arguments and
the payload length set below and above what fits.
Domain: that call site's register values, payload lengths 20 and 300 (extended advertising
data up to 1650 bytes)."""
from struct import pack

ARENA = 0x400000

LENGTHS = (20, 300)


def cases(base):
    from btdm_app_fixtures import case_memory
    args, mem = base[1]
    for length in LENGTHS:
        a = list(args)
        a[2], a[4], a[5], a[6], a[7] = 7, 0, 0, 1, 1
        arena = bytearray(bytes(mem))
        off = a[12] - ARENA
        arena[off:off + 2] = pack("<H", length)
        yield tuple(a), case_memory(arena, getattr(mem, "overlay", ()), getattr(mem, "ret_by_cb", None))
