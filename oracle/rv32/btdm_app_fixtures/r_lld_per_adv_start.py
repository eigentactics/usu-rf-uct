# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_per_adv_start (lld_per_adv.o, libbtdm_app.a, wave55).

(activity, params): starts periodic advertising: allocates the 96-byte env, builds the
channel map from p_lld_env's channel list, programs the exchange-memory control
structure (CS) and the PTI register, sets TX power, CRC init and access address, and
inserts the first event with up to 15 scheduling attempts. params (start parameters,
see f_hci_le_set_per_adv_en_cmd_handler.c): +0 interval, +2 data length field, +4/+6,
+8 offset, [10] address type, [11] TX power (127 = none), [12] PHY. Port of the flash
twin's lane-C cases (bt-controller-log "Periodic advertising start").
Model (R = 0x427000): env from r_ke_malloc (r_modules_funcs_p[288]) at R or NULL;
lld_per_adv_env (LAYOUT 0x411a00); p_lld_env (arena word) -> R+0x100 ([218] coded
500k, +219 channel list, [256] its length); the PTI configuration r_modules_funcs_p[416]
at R+0x200 or NULL; ROM rwip_priority and rwip_coex_cfg with pinned bytes (see
r_lld_con_start.py), rwip_prog_delay at its LAYOUT address; exchange memory as EM +
offset. The PTI out-parameters of r_modules_funcs_p[480] use the r_lld_con_start
model; the scheduler insertion r_ip_funcs_p[1712] answers per attempt.
Observation: env, lld_per_adv_env and CS (EM+0x400..) compared; MMIO writes recorded.
Domain: activities 0..3 (32 labelled), PHYs 1..3, TX powers -20..20 and 127, channel
lists of 0..37 data channels, intervals 6..0xffff (0 labelled: retail asserts),
insertion succeeding on attempt 1..15 or never (assert, labelled)."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import r_lld_con_start as C

ARENA = 0x400000
R = 0x427000
ENVB, LLDB, PTIB = R, R + 0x100, R + 0x200
EM = C.EM
PER_ADV_ENV = ARENA + 72192
P_LLD_ENV = 5696
PRIORITY, COEX_CFG, PROG_DELAY = ARENA + 73728, ARENA + 73216, ARENA + 73984
PARAMS = 0x2800

EXTRA_COMPARE = ((R, 0x100), (PER_ADV_ENV, 0x20), (EM + 0x400, 0x200))
CALLBACK_EFFECTS = C.CALLBACK_EFFECTS


def _case(base, act=1, interval=0x50, phy=2, power=127, addr=1, offset=4, alloc=True,
          channels=tuple(range(0, 37, 3)), coded=1, pti=(0, 1), cfg=True, inserts=(0,),
          busy=False, hook=0):
    args, mem = base[0]
    arena = bytearray(mem)
    p = bytearray(0x20)
    p[0:10] = pack("<HHHHH", interval, 0x00fb, 0x0123, 0x4567, offset)
    p[10], p[11], p[12] = addr, power & 0xff, phy
    arena[PARAMS:PARAMS + 0x20] = p
    arena[P_LLD_ENV:P_LLD_ENV + 4] = pack("<I", LLDB)
    lld = bytearray(0x110)
    lld[218] = coded
    lld[219:219 + len(channels)] = bytes(channels)
    lld[256] = len(channels)
    slots = bytearray(0x20)
    if busy:
        slots[4 * act:4 * act + 4] = pack("<I", 0x427800)
    ptib = bytes([1, 2, 3, 0, 4, 5, 1, 6, 7, 8, 0x55, 0])
    overlay = [(R, bytes((0x60 + j) & 0xff for j in range(0x100))), (PER_ADV_ENV, bytes(slots)),
               (LLDB, bytes(lld)), (PTIB, ptib), (PROG_DELAY, bytes([2])),
               (PRIORITY, bytes.fromhex(C.ROM[C.PRIORITY])), (COEX_CFG, bytes.fromhex(C.ROM[C.COEX_CFG])),
               (EM + 0x400, bytes(0x200))]
    model = {"ip_slot_2124": hook, "mod_slot_288": ENVB if alloc else 0, "mod_slot_416": PTIB if cfg else 0,
             "w56_pti": pti, "ip_slot_1712": list(inserts), "ip_slot_612": 0x0fffff00,
             "osi_slot_136": 0x00a1b2c3, "coex_slot_24": 0x1f}
    return (act, PARAMS + ARENA), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(),                                           # 2M, first insertion succeeds
    dict(hook=1),                                     # patch hook handles the start
    dict(busy=True),                                  # already started -> 12
    dict(alloc=False),                                # allocation fails (assert)
    dict(phy=1), dict(phy=3, coded=1), dict(phy=3, coded=0),
    dict(power=-20 & 0xff), dict(power=20),           # TX power set
    dict(addr=0),                                     # public address
    dict(channels=()), dict(channels=tuple(range(37))),
    dict(pti=(1, 0)), dict(pti=(2, 0)),               # PTI out of range (assert, labelled)
    dict(cfg=False),                                  # no PTI configuration
    dict(inserts=(1, 1, 0)),                          # third attempt
    dict(inserts=(1,) * 14 + (0,)),                   # fifteenth attempt succeeds
    dict(inserts=(1,) * 15),                          # never inserted (assert, labelled)
    dict(interval=6, offset=0), dict(interval=0xffff, offset=0x7fff),
    dict(interval=0),                                 # zero interval (assert, labelled)
    dict(act=0), dict(act=3),
    dict(act=32),                                     # activity beyond 31 (assert, labelled)
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
