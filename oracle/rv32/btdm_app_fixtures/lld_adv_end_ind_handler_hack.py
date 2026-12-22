# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: lld_adv_end_ind_handler_hack (llm_adv.o, lib_esp32c3_family, wave54).

Kernel handler for LLD_ADV_END_IND: (msgid, ind). ind (the LLD indication): [0]
activity id, [1] status, +2.. connection parameters copied into the slave start
request (+2/+4/+6 u16, [8], +9 local RPA, +15 peer RPA, +21 peer address, [27],
+28..+39 words, [40..42], +44 u16, +48 word, [52], [53] connected, [54] CSA, [55] peer
address type, [56] completed events). On connection it claims an activity for the
link, starts the slave, and reports LE (Enhanced) Connection Complete, Channel
Selection and, for extended HCI, Advertising Set Terminated; when the stop was
requested it completes the pending disable command.

Model: the env, sets and parameter blocks of the extended-enable fixture (same R
layout) plus env [214] pending stops, [216] slot callback enable, +45 + 10k peer-list
flags, +156 slave parameters; r_plf_funcs_p[56] configuration ([13] four sets, [21]
event-length mode 0/1/2); event buffers from r_ke_msg_alloc (r_modules_funcs_p[200])
one per allocation at R+0x600 (retail sizes 32, 20, 6 and 8).
Callee models: r_ip_funcs_p[1196] stores the claimed link id through a0 (sp+9,
`addi a0,sp,9` at +0x3ce); r_ip_funcs_p[836] stores two u16 timings through a1/a2
(sp+10 and sp+12, +0x750..+0x756) when it returns 0.
Observation: R..R+0x900 compared; each sent event (32 B, the largest allocation) and
the 40-byte start/slave request (a1 = sp+24 at r_ip_funcs_p[484] +0x17a and [1688]
+0x40a) and the 12-byte timing block of bt_rf_coex_hooks_p[1] (a2 = sp+12, +0x5f0)
snapshotted; the state hook's third argument recorded.
One direction is infeasible: +0x24a compares the set's [62] with link_id, a copy of
that same byte taken on entry, on paths (stop completion, plain end, restart) that never
write [62], so with the set enabled the two are always equal.
Domain: activity ids 0..3, link ids 0..3 and 255, the LLD statuses 0, 60 (advertising
timeout) and 67 (limit reached), set states 1..4."""
from struct import pack

from btdm_app_fixtures import activity_free_get, case_memory
from btdm_app_fixtures import f_hci_le_set_ext_adv_en_cmd_handler as E

R, ENV, TABLE, PARAMS, CFG = E.R, E.ENV, E.TABLE, E.PARAMS, E.CFG
EVT = R + 0x600

EXTRA_COMPARE = ((R, 0x900),)
CALLBACK_MEMORY = {"ip_slot_140": 32, "ip_slot_484": ((1, 40),), "ip_slot_1688": ((1, 40),),
                   "coex_slot_4": ((2, 12),)}
CALL_ARGS = {"coex_slot_0": 3}


def _claim(machine, cpu, rv, n, regs):
    # The retail callee over the case's activity table (bt-audit); the fixed answer below is
    # only for cases that do not model the table and configuration (labelled beyond domain).
    if activity_free_get(machine, cpu, rv, regs, E.ARENA + E.P_LLM_ENV):
        return
    if cpu.reg_read(rv.UC_RISCV_REG_A0) == 0:
        cpu.mem_write(regs[0], bytes([E._model(machine).get("w54_claim", 2)]))


def _timing(machine, cpu, rv, n, regs):
    if cpu.reg_read(rv.UC_RISCV_REG_A0) == 0:
        cpu.mem_write(regs[1], pack("<H", 0x0123))
        cpu.mem_write(regs[2], pack("<H", 0x0045))


CALLBACK_EFFECTS = {"ip_slot_1196": _claim, "ip_slot_836": _timing}


def _case(base, aid=1, status=0, connected=0, state=2, link=255, link_state=0, env215=2,
          env214=1, env216=0, props=0x13, peer_type=0, own=0, mode=0, sdk68=0,
          hooks=True, peer_flags=0, rets=None, claim=2, max_act=4):
    args, mem = base[0]
    arena = bytearray(mem)
    msg = bytearray(((j * 11 + 5) & 0xff) for j in range(0x40))
    msg[0], msg[1], msg[53], msg[54], msg[55], msg[56] = aid, status, connected, 1, peer_type, 9
    msg[30:36] = pack("<HHH", 0x28, 0, 0x1f4)
    arena[E.CMD:E.CMD + 0x40] = msg
    arena[E.P_LLM_ENV:E.P_LLM_ENV + 4] = pack("<I", ENV)
    arena[E.P_COEX_HOOKS:E.P_COEX_HOOKS + 4] = pack("<I", E.COEX_TBL if hooks else 0)
    arena[E.PRIV + 68] = sdk68
    env = bytearray(((j * 3 + 1) & 0xff) for j in range(0x100))
    env[8:12] = pack("<I", TABLE)
    for k in range(12):
        env[45 + 10 * k] = peer_flags
    env[198], env[214], env[215], env[216] = 0x7d, env214, env215, env216
    table = bytearray(68 * 4)
    params = bytearray(((j * 5 + 0x21) & 0xff) for j in range(0x100))
    for i in range(4):
        s = 68 * i
        table[s:s + 4] = pack("<I", PARAMS + 0x40 * i)
        table[s + 4:s + 10] = bytes([0xa0 + i] * 6)
        for off, v in ((40, 0x100 + i), (42, 31), (50, 0x180 + i), (52, 16)):
            table[s + off:s + off + 2] = pack("<H", v)
        table[s + 28:s + 32] = pack("<I", 0x11 + i)
        table[s + 62], table[s + 64] = 255, 1
        params[0x40 * i + 2:0x40 * i + 4] = pack("<H", props)
        params[0x40 * i + 11] = own
    a = 68 * aid
    table[a + 62], table[a + 64] = link, state
    if link != 255:
        table[68 * link + 64] = link_state
    cfg = bytearray(32)
    cfg[13], cfg[21] = max_act, mode
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (PARAMS, bytes(params)),
               (CFG, bytes(cfg)), (EVT, bytes((0xc0 + j) & 0xff for j in range(0x300)))]
    if hooks == "slot_null":
        overlay.append((E.COEX_TBL, bytes(8)))
    model = {"plf_slot_56": CFG, "w54_claim": claim, "ip_slot_1240": 0, "ip_slot_484": 0,
             "ip_slot_1196": 0, "ip_slot_1248": 0, "ip_slot_1224": 3, "ip_slot_832": 0x2710,
             "ip_slot_836": 0, "mod_slot_200": [EVT, EVT + 0x40, EVT + 0x80, EVT + 0xc0]}
    model.update(rets or {})
    return (0x0f07, E.CMD + E.ARENA), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(state=3, env215=1),                          # legacy disable completes
    dict(state=3, env215=2, env214=2),                # one of two stops done
    dict(state=3, env215=2, env214=1),                # last stop: disable completes
    dict(state=3, env215=2, env214=0),                # no stop pending: retail asserts (beyond domain)
    dict(status=60),                                  # advertising timeout, legacy events
    dict(status=60, rets={"ip_slot_1248": 1}),        # timeout, enhanced event
    dict(status=67),                                  # limit reached: set terminated
    dict(status=0, connected=0, env215=1),            # plain end, legacy HCI
    dict(status=0, props=0x10),                       # non-connectable: link untouched
    dict(status=0, link=3, state=2),                  # link kept while enabled
    dict(status=0, link=3, state=1),                  # link released
    dict(connected=1, rets={"ip_slot_1240": 1}),      # peer refused: restart advertising
    dict(connected=1, props=0x10, rets={"ip_slot_1240": 1}),   # restart, legacy hook kind 0
    dict(connected=1, rets={"ip_slot_1240": 1, "ip_slot_484": 7}),  # restart refused (assert)
    dict(connected=1, rets={"ip_slot_1240": 1}, hooks=False),
    dict(connected=1, link=3, link_state=4),          # connection on the reserved link
    dict(connected=1, link=3, link_state=0),          # link free: claim it
    dict(connected=1, link=3, link_state=0, max_act=3),                 # claim fails: none free below ble_max_act (assert)
    dict(connected=1, link=3, link_state=4, rets={"ip_slot_1248": 1}),    # enhanced complete
    dict(connected=1, link=3, link_state=4, peer_type=2, own=2,
         rets={"ip_slot_1248": 1}),                   # enhanced, RPAs reported
    dict(connected=1, link=3, link_state=4, peer_type=3),   # legacy complete, resolved peer
    dict(connected=1, link=3, link_state=4, peer_type=1, env216=1, sdk68=1),  # slot callback, plan
    dict(connected=1, link=3, link_state=4, mode=1),        # event length from connection interval
    dict(connected=1, link=3, link_state=4, mode=1, rets={"ip_slot_832": 0x10}),  # ... kept minimum
    dict(connected=1, link=3, link_state=4, mode=2),        # event length from timing query
    dict(connected=1, link=3, link_state=4, mode=2, rets={"ip_slot_836": 1}),     # query fails
    dict(connected=1, link=3, link_state=4, peer_flags=2),  # peer in the list: privacy update
    dict(connected=1, link=3, link_state=4, peer_flags=2, rets={"ip_slot_1224": 12}),  # not in list
    dict(connected=1, link=3, link_state=4, hooks=False),
    dict(connected=1, link=3, link_state=4, hooks="slot_null"),
    dict(connected=1, link=3, link_state=4, env215=1),      # legacy HCI: no set terminated
    dict(connected=1, link=255),                      # no link reserved (assert)
    dict(connected=1, rets={"ip_slot_1240": 1}, hooks="slot_null"),   # restart, hooks[0] NULL
    dict(connected=1, link=3, link_state=4, rets={"ip_slot_1240": 1}),  # restart keeps its link
    dict(connected=1, link=3, link_state=4, props=0x01),               # extended connectable accept
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
