# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_sch_plan_offset_req (sch_plan.o, libbtdm_app.a, wave55).

(mode, alternate, request, params): finds an offset for a periodic activity that
avoids the planned elements in sch_plan_env's list. Port of the flash twin's 20
structured cases (btdm_flash_fixtures.py "r_sch_plan_offset_req") plus a few more.

Model: the request (mode 0/2) at R = 0x427000: +8 duration, +12 alternate duration,
+16 handle, [19] parity, +20 interval, +24/+28 outputs (offset, maximum); the fixed
request (mode 1) at R+0x40: +0 interval, +4 duration, +8 offset, +12 handle; planned
elements at R+0x80 + 0x20 k: +0 next, +4 interval, +8 offset, +12 duration, +16
alternate duration, +20 handle. sch_plan_env (LAYOUT 0x412500) +0 head, g_time_msb
(0x410f00) and g_conflict_elt (0x410c00) at their wave55 LAYOUT addresses.
The clock r_modules_funcs_p[708] returns a0:a1 (model from r_sch_arb_insert.py).
Observation: R..R+0x200, sch_plan_env, g_time_msb and g_conflict_elt compared.
Seven directions remain one-way (open: overlap geometry around +0x1d0..+0x254, and
the conflict store at +0x170/+0x22c, which looks reachable only through mode 1, whose
overlap ends the scan); they are not argued infeasible.
Domain: intervals and durations in slots 0..64 (0 is the labelled assert value),
parities 0/1, handles 1..3.

bt-cases (2026-12-22): every scenario above passes both request pointers, which no real call
site does, so screen (ii) labels each one whose run reads the unused pointer register. Real
call sites (btdm_caller_args.json) pass (0, 0, request, NULL), (0, 1, request, NULL) and
(1, 0, NULL, fixed request). The scenarios in that set are therefore replayed once more, after
every earlier case, with the unused pointer NULL (SCREENED)."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import r_sch_arb_insert as A

ARENA = 0x400000
R = 0x427000
REQ, FIXED = R, R + 0x40
G_TIME_MSB, G_CONFLICT, SCH_PLAN_ENV = ARENA + 69376, ARENA + 68608, ARENA + 75008

EXTRA_COMPARE = ((R, 0x200), (SCH_PLAN_ENV, 4), (G_TIME_MSB, 1), (G_CONFLICT, 4))
CALLBACK_EFFECTS = {"mod_slot_708": A._clock}


def N(k):
    return R + 0x80 + 0x20 * k


def req(dur=4, alt_dur=6, hdl=1, parity=0, period=16):
    b = bytearray(32)
    b[8:16] = pack("<II", dur, alt_dur)
    b[16:18] = pack("<H", hdl)
    b[19] = parity
    b[20:24] = pack("<I", period)
    return bytes(b)


def fixed(period=16, dur=4, off=2, hdl=1):
    return pack("<IIIH2x", period, dur, off, hdl)


def elt(nxt=None, period=16, off=2, dur=4, alt_dur=6, hdl=2):
    return pack("<IIIIIH2x", 0 if nxt is None else N(nxt), period, off, dur, alt_dur, hdl)


def _case(base, mode, alt, r=None, f=None, elts=(), msb_prev=0, now_low=0, screened=False):
    args, mem = base[0]
    overlay = [(R, bytes(0x200)), (REQ, r or bytes(32)), (FIXED, f or bytes(16)),
               (SCH_PLAN_ENV, pack("<I", N(0) if elts else 0)), (G_TIME_MSB, bytes([msb_prev])),
               (G_CONFLICT, bytes(4))]
    overlay += [(N(k), e) for k, e in enumerate(elts)]
    model = {"w55_now": (now_low, 0), "ip_slot_2148": 0, "ip_slot_1768": 0x33}
    if screened:
        return (mode, alt, 0 if mode == 1 else REQ, FIXED if mode == 1 else 0), case_memory(mem, overlay, model)
    return (mode, alt, REQ, FIXED), case_memory(mem, overlay, model)


SCENARIOS = [
    (0, 0, dict(r=req(dur=0))),                                       # zero duration: assert (labelled)
    (0, 0, dict(r=req(dur=4, period=0), msb_prev=1)),                 # no interval -> 1, clock wrap
    (0, 1, dict(r=req(dur=4, alt_dur=6, period=16), now_low=1 << 27)),  # alternate duration, empty
    (1, 0, dict(f=fixed())),                                          # fixed request, empty list
    (1, 0, dict(f=fixed(off=20), elts=[elt()])),                      # fixed offset past interval -> 3
    (0, 0, dict(r=req(period=12), elts=[elt(1, period=0), elt(2, period=12, dur=0),
                                         elt(3, period=12, hdl=1), elt(None, period=10)])),  # skipped
    (0, 0, dict(r=req(dur=10), elts=[elt(period=16, dur=10)])),       # cycle too short -> 3
    (1, 0, dict(f=fixed(off=1), elts=[elt(off=3)])),                  # fixed overlap: conflict
    (0, 0, dict(r=req(parity=1), elts=[elt(off=1)])),                 # same start: moved, odd parity
    (0, 0, dict(r=req(dur=2), elts=[elt(1, off=6, dur=2), elt(None, off=14, dur=4, hdl=3)])),
    (1, 0, dict(f=fixed(dur=5, off=13), elts=[elt(off=1, dur=3)])),   # end wraps over the element
    (1, 0, dict(f=fixed(dur=4, off=13), elts=[elt(off=4, dur=3)])),   # end wraps, clear
    (0, 0, dict(r=req(period=8), elts=[elt(1, period=8, off=0), elt(None, period=8, off=4, hdl=3)])),
    (1, 0, dict(f=fixed(off=16))),                                    # offset past interval -> 3
    (0, 1, dict(r=req(dur=2, alt_dur=4), elts=[elt(period=8, off=0, dur=2, alt_dur=4)])),
    (0, 0, dict(r=req(period=24), elts=[elt(1, period=8, off=0), elt(None, period=24, off=4, hdl=3)])),
    (0, 0, dict(r=req(dur=2, period=8), elts=[elt(period=16, off=0, dur=3)])),
    (1, 0, dict(f=fixed(dur=3, off=3), elts=[elt(off=1, dur=4)])),
    (1, 0, dict(f=fixed(dur=2, off=1), elts=[elt(off=14, dur=4)])),
    (2, 0, dict(r=req(), elts=[elt(off=0)])),                         # mode 2: overlap moves on
    (1, 0, dict(f=fixed(dur=2, off=6), elts=[elt(1, off=1, dur=2), elt(None, off=10, dur=2, hdl=3)])),
    (0, 0, dict(r=req(dur=3, parity=1, period=32), elts=[elt(period=16, off=5, dur=4)])),
    (0, 0, dict(r=req(dur=4, period=16), elts=[elt(period=32, off=8, dur=4)]),),
    (0, 0, dict(r=req(), msb_prev=1, now_low=1 << 27)),                 # msb stays set: no wrap update
    (0, 0, dict(r=req(dur=6, period=16), elts=[elt(period=16, off=3, dur=2)])),   # element inside the window
    (0, 0, dict(r=req(dur=2, period=16), elts=[elt(period=16, off=0, dur=8)])),   # window inside the element
    (0, 0, dict(r=req(dur=3, period=16, parity=1), elts=[elt(period=16, off=14, dur=6)])),  # element wraps
    (1, 0, dict(f=fixed(dur=4, off=8), elts=[elt(off=8, dur=4)])),      # same start, fixed
    (1, 0, dict(f=fixed(dur=2, off=9), elts=[elt(off=8, dur=6)])),      # inside, fixed
    (1, 0, dict(f=fixed(dur=8, off=6), elts=[elt(off=8, dur=2)])),      # covers, fixed
]


CALLER_MODES = ((0, 0), (0, 1), (1, 0))   # (mode, alternate) of the real call sites


def cases(base):
    for mode, alt, kw in SCENARIOS:
        yield _case(base, mode, alt, **kw)
    for mode, alt, kw in SCENARIOS:
        if (mode, alt) in CALLER_MODES:
            yield _case(base, mode, alt, screened=True, **kw)
