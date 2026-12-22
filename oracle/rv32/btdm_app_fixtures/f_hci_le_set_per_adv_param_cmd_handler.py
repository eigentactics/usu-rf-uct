# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_per_adv_param_cmd_handler (llm_adv.o, lib_esp32c3_family, wave54).

HCI LE Set Periodic Advertising Parameters: (cmd, opcode) returning 1 when the
command buffer is kept as the periodic set's parameter block. cmd: [0] handle, +2 u16
interval min, +4 u16 interval max, +6 properties.

Model: the env, sets and parameter blocks of the extended-enable fixture (same R
layout); the advertising set's [61] periodic id; the periodic set's +0 parameter
pointer (a kept HCI message's parameters, released with r_modules_funcs_p[216] at
pointer - 12, the kernel message header), +42 timing and [64] state (10 configured).
Callee models: the handle lookup and the free-activity allocator storing the new
periodic id through a0 (retail `addi a0,sp,3` at +0x18a, then `lbu` of sp+3).
Observation: R..R+0x500 compared; the 12-byte coexistence block bt_rf_coex_hooks_p[1]
receives at a2 = sp+4 (stores at sp+4..sp+15, `addi a2,sp,4` at +0x15a) snapshotted.
One direction is infeasible: the second handle test at +0x8c (`li a5,239; bltu`)
repeats the one before the lookup, which already rejected handles above 239.
Domain: handles 0..3 (240 rejected), interval pairs with max below, equal to and above
min, advertising properties with and without the connectable/scannable/legacy/
anonymous bits, secondary PHYs 1..3."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_hci_le_set_ext_adv_en_cmd_handler as E

R, ENV, TABLE, PARAMS = E.R, E.ENV, E.TABLE, E.PARAMS
OLD = R + 0x480                       # a previously kept parameter block (header at -12)

EXTRA_COMPARE = ((R, 0x500),)
CALLBACK_MEMORY = {"coex_slot_4": ((2, 12),)}
CALLBACK_EFFECTS = {"ip_slot_1348": E._lookup, "ip_slot_1196": E._free_act}


def _case(base, handle=1, env215=0, per_id=2, per_state=10, old=True, imin=0x50,
          imax=0x90, props=0x00, phy2=2, coded=0, hooks=True, ids=None, aux=None, rets=None, busy=False):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[E.CMD:E.CMD + 8] = bytes([handle, 0]) + pack("<HHH", imin, imax, 0x0040)
    arena[E.P_LLM_ENV:E.P_LLM_ENV + 4] = pack("<I", ENV)
    arena[E.P_COEX_HOOKS:E.P_COEX_HOOKS + 4] = pack("<I", E.COEX_TBL if hooks else 0)
    env = bytearray(0x100)
    env[8:12] = pack("<I", TABLE)
    env[215] = env215
    table = bytearray(((j * 7 + 3) & 0xff) for j in range(68 * 4))
    params = bytearray(((j * 5 + 0x21) & 0xff) for j in range(0x100))
    for i in range(4):
        s = 68 * i
        table[s:s + 4] = pack("<I", PARAMS + 0x40 * i)
        table[s + 61], table[s + 64] = 255, 0
    a = 68 * 1
    params[0x40 + 2:0x40 + 4] = pack("<H", props)
    params[0x40 + 23] = phy2
    table[a + 61], table[a + 64] = per_id, 1
    for p in {per_id, (aux or [3])[0]}:
        if p != 255:
            table[68 * p:68 * p + 4] = pack("<I", OLD if old else 0)
            table[68 * p + 42:68 * p + 44] = pack("<H", 0x77)
            table[68 * p + 64] = per_state if p == per_id else 0
    if busy:
        for i in range(4):
            table[68 * i + 64] = table[68 * i + 64] or 1
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (PARAMS, bytes(params)),
               (E.CFG, bytes(13) + bytes([4]) + bytes(2))]   # r_sdk_config_get_opts: ble_max_act 4
    if hooks == "slot_null":
        overlay.append((E.COEX_TBL + 4, bytes(4)))
    model = {"plf_slot_56": E.CFG, "w54_ids": {str(k): v for k, v in (ids or {}).items()}, "w54_aux": list(aux or [3]),
             "ip_slot_1196": 0, "lld_phy_coded_500k_get": coded}
    model.update(rets or {})
    return (E.CMD + E.ARENA, 0x203e), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(env215=1),                                   # legacy HCI in use -> 12
    dict(handle=240),                                 # reserved handle -> 18
    dict(ids={1: 255}),                               # unknown handle -> 66
    dict(per_id=255, busy=True),                      # no free activity -> 7
    dict(per_id=255, aux=[3]),                        # new periodic set 3
    dict(per_id=255, aux=[3], old=False),             # new periodic set without old block
    dict(per_state=11),                               # periodic set busy -> 12
    dict(imin=0x90, imax=0x50),                       # max below min -> 18
    dict(imin=0x60, imax=0x60),                       # equal bounds accepted
    dict(props=0x01),                                 # connectable -> 18
    dict(props=0x20),                                 # anonymous -> 18
    dict(props=0x04),                                 # directed non-connectable accepted
    dict(old=False),                                  # no previous parameter block
    dict(phy2=3, coded=1),                            # coded secondary PHY reported as is
    dict(phy2=3, coded=0),                            # coded PHY, 500k off
    dict(phy2=1),                                     # 1M secondary PHY
    dict(hooks=False),                                # no hook table
    dict(hooks="slot_null"),                          # hooks[1] NULL
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
