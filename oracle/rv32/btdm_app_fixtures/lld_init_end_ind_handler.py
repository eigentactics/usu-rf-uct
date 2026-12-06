# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: lld_init_end_ind_handler (llm_init.o, libbtdm_app.a, wave55).

Kernel handler for LLD_INIT_END_IND: (msgid, ind). ind: [0] initiator activity, [1]
connected, +2 local RPA, +8 peer RPA, +14 peer address, +20 access address, +24/+26
interval and latency, +28 word, [32] peer address type, [38] PHY index, [39], +44 CRC
init, [48] hop, [49] SCA, [52] channel selection. On a connection it starts the
master (r_ip_funcs_p[1688] with a 40-byte start block), plans its events, records the
peer, notifies coexistence, reports LE (Enhanced) Connection Complete and Channel
Selection, and frees the kept create-connection command (pending - 12).
Model: the env, activity table and configuration of the extended-create fixture
(f_hci_le_ext_create_con_cmd_handler.py, R layout), with the kept command at R+0x340
(16-byte PHY blocks from +0: [1] own address flags, +18..+25 interval, latency, CE
lengths per PHY), env [34] first-connection flag, [216] slot callback, +45 + 10k
peer-list flags; event buffers from r_ke_msg_alloc at R+0x600.. per allocation;
the timing query r_ip_funcs_p[836] modelled as in lld_adv_end_ind_handler_hack.py.
Observation: R..R+0x800 compared; the 40-byte start block (a1 of [1688]), each sent
event (32 B) and the 12-byte coexistence block of hooks[1] snapshotted.
Domain: activities 0..3 (4 = beyond the configured count, labelled: retail asserts),
states 5 and others, connected or not, PHY index 0..2, address types 0..3, the three
event-length modes."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_hci_le_ext_create_con_cmd_handler as X
from btdm_app_fixtures import lld_adv_end_ind_handler_hack as E

R = X.R
KEPT, EVT = R + 0x340, R + 0x600
P_PRIV = 5728
EXTRA_COMPARE = ((R, 0x800),)
CALLBACK_MEMORY = {"ip_slot_1688": ((1, 40),), "ip_slot_140": 32, "coex_slot_4": ((2, 12),)}
CALL_ARGS = {"coex_slot_0": 3}
CALLBACK_EFFECTS = {"ip_slot_836": E._timing}


def _case(base, aid=1, state=5, connected=1, kept=True, phy=0, addr_type=0, own_flags=0,
          env34=0, env216=0, mode=0, peer_flags=0, env215=2, hooks=True, rets=None):
    args, mem = X._case(base, env215=env215, hooks=hooks, states=tuple(state if i == aid else 0 for i in range(4)))
    arena = bytearray(mem)
    ind = bytearray(((j * 9 + 4) & 0xff) for j in range(0x40))
    ind[0], ind[1], ind[32], ind[38], ind[52] = aid, connected, addr_type, phy, 1
    ind[24:28] = pack("<HH", 0x28, 0)
    arena[X.CMD:X.CMD + 0x40] = ind
    arena[P_PRIV + 16:P_PRIV + 18] = pack("<H", 0x10)
    overlay = list(mem.overlay)
    env = bytearray(((j * 3 + 1) & 0xff) for j in range(0x100))
    env[8:12] = pack("<I", X.TABLE)
    for k in range(12):
        env[45 + 10 * k] = peer_flags
    env[34], env[198], env[215], env[216] = env34, 0, env215, env216
    overlay.append((X.ENV, bytes(env)))
    if aid < 4:
        overlay.append((X.TABLE + 68 * aid, pack("<I", KEPT if kept else 0)))
    kp = bytearray(((j * 5 + 2) & 0xff) for j in range(0x40))
    kp[1] = own_flags
    overlay += [(KEPT - 12, bytes(12) + bytes(kp)), (EVT, bytes((0xc0 + j) & 0xff for j in range(0x200)))]
    cfg = bytearray(32)
    cfg[13], cfg[21] = 4, mode
    overlay.append((X.CFG, bytes(cfg)))
    model = dict(mem.ret_by_cb)
    model.update({"ip_slot_1248": 0, "ip_slot_1224": 3, "ip_slot_832": 0x2710, "ip_slot_836": 0,
                  "mod_slot_200": [EVT, EVT + 0x40, EVT + 0x80]})
    model.update(rets or {})
    return (0x0f03, X.CMD + X.ARENA), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(state=3),                                    # not initiating: retail reports
    dict(kept=False),                                 # cancelled: command complete
    dict(connected=0),                                # ended without a connection
    dict(connected=0, hooks=False), dict(connected=0, env215=1),
    dict(),                                           # connected, legacy complete
    dict(rets={"ip_slot_1248": 1}),                   # enhanced complete
    dict(rets={"ip_slot_1248": 1}, own_flags=2, addr_type=2),   # RPAs reported
    dict(addr_type=3), dict(addr_type=1),
    dict(phy=2), dict(env34=1), dict(env216=1),
    dict(mode=1), dict(mode=1, rets={"ip_slot_832": 0x10}),
    dict(mode=2), dict(mode=2, rets={"ip_slot_836": 1}),
    dict(peer_flags=2), dict(peer_flags=2, rets={"ip_slot_1224": 12}),
    dict(hooks=False), dict(hooks="slot_null"),
    dict(aid=4),                                      # beyond the configured count (labelled)
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
