# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_sync_start (lld_sync.o, libbtdm_app.a, wave55).

(index, params): starts periodic-advertising synchronisation: allocates the 112-byte
sync env, derives the first anchor, window widening and skip from the SyncInfo, and
programs the exchange-memory control structure and the PTI register. params: +0
SyncInfo pointer (+0 u16 offset, [2] offset units (1 = 300 us), +4 interval, +6
channel map (5 B, high byte bits 0..4), [11] SCA, +12/+14/+16 access address and CRC
words, [18], +20 event counter), +4 anchor clock, +8 extra delay, [10] flags, [11],
+12 requested skip, +14 timeout. Port of the flash twin's lane-C start cases
(bt-controller-log "Periodic sync start") with this verifier's slots.
Model (R = 0x427000): the env from r_ke_malloc at R or NULL; lld_sync_env (LAYOUT
0x411b00) slot free or busy; the platform configuration r_plf_funcs_p[56] at R+0x100
([13] four activities); SyncInfo and params at R+0x140/R+0x180; the PTI configuration
r_modules_funcs_p[416] at R+0x1c0 or NULL; exchange memory as EM + offset and the
PTI out-parameters as in r_lld_con_start.py; pinned ROM rwip_priority/rwip_coex_cfg.
Observation: env, slot and the control structure compared; MMIO writes recorded.
The eleven remaining directions are the `index > 11` / `index & ~31` assertions of the
PTI and CS writes (+0x27a..+0x552, +0x69c): an index past the configured activity count
already returned at the entry check, and the controller configures far fewer than 12
activities, so they cannot be taken in the domain.
Domain: indices 0..3 (4 beyond the configured count, labelled), intervals 6..0xffff
and 0 (labelled: divide by zero), timeouts and skips around timeout/interval - 6."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import r_lld_con_start as C
from btdm_app_fixtures import r_sch_arb_insert as A

ARENA = 0x400000
R = 0x427000
ENVB, PLAT, SYNC, PARAMS, PTI = R, R + 0x100, R + 0x140, R + 0x180, R + 0x1c0
EM = C.EM
SYNC_ENV = ARENA + 72448
PRIORITY, COEX_CFG, LOG = ARENA + 73728, ARENA + 73216, ARENA + 68352

EXTRA_COMPARE = ((R, 0x80), (SYNC_ENV, 0x20), (EM + 0x400, 0x200))
CALLBACK_EFFECTS = dict(C.CALLBACK_EFFECTS, mod_slot_708=A._clock)


def _case(base, index=1, alloc=True, busy=False, offset=10, units=0, interval=0x50, chmap_hi=0x1f,
          counter=5, delay=100, skip=3, timeout=0x200, pti=(0, 1), cfg=True, log=0):
    args, mem = base[0]
    sync = bytearray(24)
    sync[0:2] = pack("<H", offset)
    sync[2] = units
    sync[4:6] = pack("<H", interval)
    sync[6:11] = bytes([0xff, 0xff, 0xff, 0xff, chmap_hi])
    sync[11] = 4
    sync[12:18] = pack("<HHH", 0x1234, 0x5678, 0x9abc)
    sync[18] = 0x5a
    sync[20:22] = pack("<H", counter)
    params = pack("<IIHBBHH", SYNC, 0x00012345, delay, 0x21, 7, skip, timeout)
    plat = bytearray(32)
    plat[13] = 4
    slots = bytearray(0x20)
    if busy:
        slots[4 * index:4 * index + 4] = pack("<I", 0x427800)
    overlay = [(R, bytes((0x50 + j) & 0xff for j in range(0x80))), (SYNC_ENV, bytes(slots)),
               (PLAT, bytes(plat)), (SYNC, bytes(sync)), (PARAMS, params),
               (PTI, bytes([1, 2, 3, 0, 4, 5, 1, 6, 7, 8, 0x55, 0])), (LOG, pack("<i", log)),
               (PRIORITY, bytes.fromhex(C.ROM[C.PRIORITY])), (COEX_CFG, bytes.fromhex(C.ROM[C.COEX_CFG])),
               (EM + 0x400, bytes(0x200))]
    model = {"plf_slot_56": PLAT, "mod_slot_288": ENVB if alloc else 0, "mod_slot_416": PTI if cfg else 0,
             "w56_pti": pti, "w55_now": (0x0123456, 0)}
    return (index, PARAMS), case_memory(mem, overlay, model)


SCENARIOS = [
    dict(), dict(index=0), dict(index=3),
    dict(index=4),                                    # beyond the configured count (labelled)
    dict(busy=True),                                  # slot in use (assert)
    dict(alloc=False),                                # allocation fails (assert)
    dict(units=1, offset=200),                        # 300 us offset units
    dict(delay=624), dict(delay=625),
    dict(skip=0), dict(skip=0xffff),                  # requested skip below / above the limit
    dict(timeout=0x10, interval=0x50),                # timeout shorter than six intervals: no skip
    dict(interval=0),                                 # zero interval (labelled: DIVU by zero)
    dict(counter=0),                                  # event counter wraps
    dict(chmap_hi=0x3f),                              # channel-map high byte beyond 5 bits (assert)
    dict(pti=(1, 1)), dict(pti=(2, 0)),               # PTI, out of range (labelled)
    dict(cfg=False), dict(log=3),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
