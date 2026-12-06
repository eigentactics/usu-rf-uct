# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_per_adv_en_cmd_handler (llm_adv.o, lib_esp32c3_family, wave54).

HCI LE Set Periodic Advertising Enable: (cmd, opcode), cmd[0] enable, cmd[1] handle.

Model: the env, sets and parameter blocks of the extended-enable fixture (same R
layout). The advertising set's [61] names its periodic set; the periodic set has its
own parameter block (+2/+4 interval min/max, +6 properties), +40 data word, +42
length, +44 pending buffer and [64] state (10 configured, 11 enable pending, 12
enabled, 13 stopping). Callee models: the handle lookup (unknown handles return 255)
and the schedule request's output words, from the extended-enable fixture.
Observation: R..R+0x500 compared; the request block at r_ip_funcs_p[1784] (a0 =
sp+16, `addi a0,sp,16` at +0x124; inputs +0..+19, the callee writes +20/+24) and the
13-byte start block at [776] (a1 = sp, `mv a1,sp` at +0x132; the body writes sp+0..12)
are snapshotted; the coexistence hook's third argument (enabled) is recorded.
One direction is infeasible: +0xc0 `beqz a4` tests properties & 19 after +0x9c..+0xa0
rejected properties & 51 (a superset of the bits), so it is never nonzero there.
Domain: handles 0..3 (240 rejected), periodic ids 0..3 or 255 (none), the periodic
states above, sdk_cfg_priv_opts+14 bit 4 (relaxed disable) clear or set."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_hci_le_set_ext_adv_en_cmd_handler as E

R, ENV, TABLE, PARAMS = E.R, E.ENV, E.TABLE, E.PARAMS

EXTRA_COMPARE = ((R, 0x500),)
CALLBACK_MEMORY = {"ip_slot_1784": ((0, 20),), "ip_slot_776": ((1, 13),)}
CALL_ARGS = {"coex_slot_0": 3}
CALLBACK_EFFECTS = {"ip_slot_1348": E._lookup, "ip_slot_1784": E._plan}


def _case(base, enable=1, handle=1, env215=0, adv_state=2, per_state=11, per_id=2,
          props=0x00, pending=0, relaxed=0, hooks=True, ids=None, rets=None):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[E.CMD:E.CMD + 2] = bytes([enable, handle])
    arena[E.P_LLM_ENV:E.P_LLM_ENV + 4] = pack("<I", ENV)
    arena[E.P_COEX_HOOKS:E.P_COEX_HOOKS + 4] = pack("<I", E.COEX_TBL if hooks else 0)
    arena[E.PRIV + 14:E.PRIV + 16] = pack("<H", 16 if relaxed else 0)
    env = bytearray(0x100)
    env[8:12] = pack("<I", TABLE)
    env[215] = env215
    table = bytearray(((j * 7 + 3) & 0xff) for j in range(68 * 4))
    params = bytearray(((j * 5 + 0x21) & 0xff) for j in range(0x100))
    for i in range(4):
        s = 68 * i
        table[s:s + 4] = pack("<I", PARAMS + 0x40 * i)
        table[s + 44:s + 46] = pack("<H", 0)
        table[s + 61], table[s + 64] = 255, 0
    a, p = 68 * 1, 68 * 2
    params[0x40 * 1 + 2:0x40 * 1 + 4] = pack("<H", props)
    table[a + 61], table[a + 64] = per_id, adv_state
    table[p + 64] = per_state
    table[p + 40:p + 44] = pack("<I", 0x0a0b0c0d)
    table[p + 42:p + 44] = pack("<H", 0x4f)
    table[p + 44:p + 46] = pack("<H", pending)
    params[0x40 * 2 + 2:0x40 * 2 + 8] = pack("<HHH", 0x50, 0x90, 0x0040)
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (PARAMS, bytes(params))]
    if hooks == "slot_null":
        overlay.append((E.COEX_TBL, bytes(4)))
    model = {"w54_ids": {str(k): v for k, v in (ids or {}).items()}, "ip_slot_1364": 0x2c,
             "ip_slot_1784": 0, "ip_slot_776": 0, "ip_slot_780": 0}
    model.update(rets or {})
    return (E.CMD + E.ARENA, 0x203a), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(env215=1),                                   # legacy HCI in use -> 12
    dict(enable=2),                                   # bad enable -> 18
    dict(handle=240),                                 # reserved handle -> 18
    dict(ids={1: 255}),                               # unknown handle -> 66
    dict(per_id=255),                                 # no periodic set -> 66
    dict(pending=0x120),                              # periodic data pending -> 12
    dict(props=0x01),                                 # connectable advertising -> 12
    dict(props=0x20),                                 # anonymous advertising -> 12
    dict(per_state=13),                               # still stopping -> 12
    dict(per_state=10, adv_state=1),                  # configured, advertising off: pending
    dict(per_state=10, adv_state=2),                  # configured, advertising on: start
    dict(per_state=11, adv_state=1),                  # pending, advertising off
    dict(per_state=12, adv_state=2),                  # already enabled
    dict(per_state=11, rets={"ip_slot_1784": 1}),     # no schedule slot -> 13
    dict(per_state=11, rets={"ip_slot_776": 0x0c}),   # start refused
    dict(per_state=11, hooks=False),                  # started, no hook table
    dict(per_state=11, hooks="slot_null"),            # started, hooks[0] NULL
    dict(enable=0, per_state=11),                     # disable while pending -> configured
    dict(enable=0, per_state=10),                     # disable while off -> 12
    dict(enable=0, per_state=10, relaxed=1),          # ... relaxed -> 254
    dict(enable=0, per_state=12, adv_state=2),        # stop, unlink, hook (per, 4, 0)
    dict(enable=0, per_state=12, adv_state=1),        # stop, advertising off: no unlink
    dict(enable=0, per_state=12, adv_state=2, props=0x02),  # stop, scannable: no unlink
    dict(enable=0, per_state=12, rets={"ip_slot_780": 0x0c}),  # stop refused
    dict(enable=0, per_state=12, hooks=False),
    dict(enable=0, per_state=12, hooks="slot_null"),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
