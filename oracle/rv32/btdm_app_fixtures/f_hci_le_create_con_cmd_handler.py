# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_create_con_cmd_handler (llm_init.o, libbtdm_app.a, wave55).

HCI LE Create Connection (legacy): (cmd, opcode). cmd (unpacked): +0 scan interval,
+2 scan window, [4] filter policy, [5] peer type, +6 peer address, [12] own address
type, +14/+16 interval min/max, +18 latency, +20 timeout, +22/+24 CE min/max.

Model: the env, activity table, configuration, interval floor and callee models of the
extended-create fixture (f_hci_le_ext_create_con_cmd_handler.py, same R layout). The
58-byte initiator record (retail `li a3,58` for r_modules_funcs_p[200]) is handed out
at R+0x340, inside the compared region, or is NULL.
Observation: R..R+0x400 compared; the 32-byte plan at r_ip_funcs_p[1784] (frame+16)
and the 64-byte initiator request at [1172] (frame+48) snapshotted; the coexistence
hook's third argument recorded.
One direction is infeasible: +0x402 is the own-type switch's assertion arm (line 260),
reached only for own > 3, which the earlier `own_type > 3` check rejected.
Domain: the HCI ranges the body checks and one value past each bound."""
from struct import pack

from btdm_app_fixtures import f_hci_le_ext_create_con_cmd_handler as X
from btdm_app_fixtures import case_memory

REC = X.R + 0x340
EXTRA_COMPARE = X.EXTRA_COMPARE
CALLBACK_MEMORY = X.CALLBACK_MEMORY
CALL_ARGS = X.CALL_ARGS
CALLBACK_EFFECTS = X.CALLBACK_EFFECTS

DEF = dict(si=0x60, sw=0x30, policy=0, peer_type=0, own=0, imin=0x18, imax=0x28, lat=0,
           to=0xc8, cmin=6, cmax=12)


def _case(base, record=True, **kw):
    p = dict(DEF, **{k: v for k, v in kw.items() if k in DEF})
    rest = {k: v for k, v in kw.items() if k not in DEF}
    args, mem = X._case(base, **rest)
    arena = bytearray(mem)
    cmd = bytearray(0x20)
    cmd[0:4] = pack("<HH", p["si"], p["sw"])
    cmd[4], cmd[5] = p["policy"], p["peer_type"]
    cmd[6:12] = bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0xce])
    cmd[12] = p["own"]
    cmd[14:26] = pack("<6H", p["imin"], p["imax"], p["lat"], p["to"], p["cmin"], p["cmax"])
    arena[X.CMD:X.CMD + 0x40] = bytes(cmd) + bytes(0x20)
    model = dict(mem.ret_by_cb)
    model["mod_slot_200"] = REC if record else 0
    overlay = list(mem.overlay) + [(REC, bytes((0x30 + j) & 0xff for j in range(58)))]
    return args, case_memory(arena, overlay, model)


SCENARIOS = [
    dict(env215=2),                                   # extended HCI in use -> 12
    dict(states=(0, 0, 5, 0)),                        # initiator active -> 12
    dict(),                                           # public start
    dict(own=1, privacy=1),                           # random address, privacy
    dict(own=3), dict(own=2),                         # RPA fallbacks
    dict(policy=1, rets={"ip_slot_1240": 1}),         # filter list: no peer check
    dict(policy=0, rets={"ip_slot_1240": 1}),         # peer connected -> 11
    dict(own=1, rets={"mod_slot_0": 1}),              # random address unset -> 18
    dict(si=0x20, sw=0x30),                           # window above interval -> 18
    dict(si=0x30, sw=3),                              # window below 4 -> 18
    dict(si=0x4001, sw=0x30),                         # interval above 0x4000 -> 18
    dict(imin=0x30, imax=0x20),                       # interval max below min -> 18
    dict(cmin=12, cmax=6),                            # CE max below min -> 18
    dict(imin=5),                                     # below floor -> 18
    dict(imax=3201),                                  # above 3200 -> 18
    dict(to=9), dict(to=3201),                        # timeout out of range -> 18
    dict(lat=500),                                    # latency too high -> 18
    dict(peer_type=4),                                # bad peer type -> 18
    dict(own=4),                                      # bad own type -> 18
    dict(imax=0x28, lat=4, to=0x32),                  # (lat+1)*imax >= 4*timeout -> 18
    dict(imax=0x28, lat=4, to=0x33),                  # just inside
    dict(states=(1, 1, 1, 1)),                        # no free activity -> 7 (retail answer, bt-audit)
    dict(rets={"ip_slot_1784": 1}),                   # no schedule -> 13
    dict(rets={"ip_slot_1172": 0x0c}),                # start refused -> 3
    dict(cmin=2, cmax=3),                             # event length floor
    dict(imin=8, imax=8, cmin=40, cmax=50),           # event length clamped
    dict(record=False),                               # no initiator record
    dict(hooks=False), dict(hooks="slot_null"),
    dict(free=3, states=(1, 1, 1, 0)),                # last activity free
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
