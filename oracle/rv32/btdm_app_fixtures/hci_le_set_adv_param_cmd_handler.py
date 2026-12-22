# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: hci_le_set_adv_param_cmd_handler (llm_adv.o, lib_esp32c3_family, wave54).

HCI LE Set Advertising Parameters (legacy): (cmd, opcode). cmd is the unpacked
command: +0 u16 minimum interval, +2 u16 maximum interval, [4] type, [5] own address
type, [6] peer address type, +7 peer address, [13] channel map, [14] filter policy.

Model: the env, sets and parameter blocks of the extended-enable fixture (same R
layout); r_plf_funcs_p[240] configuration ([34] connectable legacy allowed, [37]
legacy advertising allowed); adv_evt_type2prop with the pinned ROM bytes
(esp32c3_rev3_rom.elf 0x3ff1f760: 13 1d 12 10 15) at its wave54 LAYOUT address.
Callee models: the legacy-id lookup and the free-activity allocator's out-parameter
(retail `addi a0,sp,...` then `lbu` of the same slot), as in hci_le_set_adv_en.
Observation: R..R+0x500 compared (the body writes the set and its parameter block);
the coex hook bt_rf_coex_hooks_p[1](id, 0, data) gets a 12-byte block at a2 = sp+4
(`addi a2,sp,4` at +0x26a, called at +0x284), snapshotted.
Domain: interval bounds around the HCI limits 0x0020..0x4000 (the body checks 8 and
0x4000), types 0..5 (5 rejected), own address types 0..3 and 4 (rejected), channel
maps 0..8, filter policies 0..4. One branch direction is infeasible: the own-address
switch's assertion arm (+0x290 `beq s7(own),3` falling through to r_plf_funcs_p[12]
with line 244) needs own > 3, which the range check `cmd[5] > 3` already rejected."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_hci_le_set_ext_adv_en_cmd_handler as E
from btdm_app_fixtures import hci_le_set_adv_en_cmd_handler as L

R, ENV, TABLE, PARAMS, CFG240 = E.R, E.ENV, E.TABLE, E.PARAMS, L.CFG240
TYPE2PROP = E.ARENA + 67072
ROM_TYPE2PROP = bytes.fromhex("131d121015000000")

EXTRA_COMPARE = ((R, 0x500),)
CALLBACK_MEMORY = {"coex_slot_4": ((2, 12),)}
CALLBACK_EFFECTS = {"ip_slot_1348": L._lookup, "ip_slot_1196": E._free_act}


def _case(base, legacy_id=1, env215=0, cfg37=1, cfg34=1, state=1, imin=0x20, imax=0x40,
          typ=0, own=0, peer_type=0, chmap=7, policy=0, hooks=True, rets=None, aux=None, busy=False):
    args, mem = base[0]
    arena = bytearray(mem)
    cmd = bytearray(16)
    cmd[0:4] = pack("<HH", imin, imax)
    cmd[4], cmd[5], cmd[6] = typ, own, peer_type
    cmd[7:13] = bytes([0x91, 0x92, 0x93, 0x94, 0x95, 0x96])
    cmd[13], cmd[14] = chmap, policy
    arena[E.CMD:E.CMD + 16] = cmd
    arena[E.P_LLM_ENV:E.P_LLM_ENV + 4] = pack("<I", ENV)
    arena[E.P_COEX_HOOKS:E.P_COEX_HOOKS + 4] = pack("<I", E.COEX_TBL if hooks else 0)
    env = bytearray(0x100)
    env[8:12] = pack("<I", TABLE)
    env[12:18] = bytes([0x01, 0x02, 0x03, 0x04, 0x05, 0x06])
    env[18:24] = bytes([0x71, 0x72, 0x73, 0x74, 0x75, 0xc6])
    env[215] = env215
    table = bytearray(68 * 4)
    params = bytearray(((j * 3 + 0x41) & 0xff) for j in range(0x100))
    for i in range(4):
        s = 68 * i
        table[s:s + 4] = pack("<I", PARAMS + 0x40 * i)
        table[s + 4:s + 10] = bytes([0xee] * 6)
        table[s + 61], table[s + 64] = 7, state if i == (legacy_id if legacy_id != 255 else 0) else 0
        if busy and table[s + 64] == 0:
            table[s + 64] = 1
    cfg240 = bytearray(64)
    cfg240[34], cfg240[37] = cfg34, cfg37
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (PARAMS, bytes(params)),
               (CFG240, bytes(cfg240)), (E.CO_NULL, bytes(6)), (TYPE2PROP, ROM_TYPE2PROP),
               (E.CFG, bytes(13) + bytes([4]) + bytes(2))]   # r_sdk_config_get_opts: ble_max_act 4
    if hooks == "slot_null":
        overlay.append((E.COEX_TBL + 4, bytes(4)))
    model = {"plf_slot_56": E.CFG, "plf_slot_240": CFG240, "w54_legacy_id": legacy_id, "w54_aux": list(aux or [2]),
             "ip_slot_1196": 0, "mod_slot_0": 0}
    model.update(rets or {})
    return (E.CMD + E.ARENA, 0x2006), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(env215=2),                                   # extended HCI in use -> 12
    dict(cfg37=0),                                    # legacy not allowed -> 12
    dict(legacy_id=255, busy=True),                   # no free activity -> 7
    dict(legacy_id=255, aux=[2]),                     # new legacy activity 2
    dict(state=2),                                    # set enabled -> 12
    dict(typ=5),                                      # bad type -> 18
    dict(imin=0x40, imax=0x20),                       # max below min -> 18
    dict(imin=7, imax=0x20),                          # min below 8 -> 18
    dict(imin=0x20, imax=0x4001),                     # max above 0x4000 -> 18
    dict(imin=8, imax=0x4000),                        # bounds accepted
    dict(typ=1, imin=0, imax=0),                      # high duty directed ignores intervals
    dict(chmap=0),                                    # empty channel map -> 18
    dict(chmap=8),                                    # channel map above 7 -> 18
    dict(policy=4),                                   # bad filter policy -> 18
    dict(own=4),                                      # bad own address type -> 18
    dict(peer_type=2),                                # bad peer type -> 18
    dict(cfg34=0, typ=0),                             # connectable not allowed -> 18
    dict(cfg34=0, typ=2),                             # scannable allowed
    dict(cfg34=0, typ=3, own=1, chmap=5, policy=3),   # non-connectable, random address
    dict(typ=1, rets={"mod_slot_0": 1}),              # directed, peer address unset -> 18
    dict(typ=4, policy=2, own=2),                     # low duty directed: policy dropped
    dict(typ=1, own=3, peer_type=1),                  # directed, RPA with random fallback
    dict(hooks=False),                                # no hook table
    dict(hooks="slot_null"),                          # hooks[1] NULL
    dict(imin=0x123, imax=0x3456, chmap=6, policy=1), # interval bytes reported to the hook
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
