# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: hci_le_set_adv_en_cmd_handler (llm_adv.o, lib_esp32c3_family, wave54).

HCI LE Set Advertising Enable (legacy): (cmd, opcode), cmd[0] = enable. The legacy
set is the activity r_llm_adv_hdl_to_id(255, 0) returns (`li a1,0` at +0x4c; handle
255 is the legacy advertising handle), or a fresh one from the free-activity allocator.

Model: the llm env, advertising sets and parameter blocks of the extended-enable
fixture (f_hci_le_set_ext_adv_en_cmd_handler.py, same R layout), plus env +12 public
and +18 random address, and two configurations: r_plf_funcs_p[240] ([37] legacy
advertising allowed) and r_plf_funcs_p[56] ([13] number of sets, 4).
Callee models: the handle lookup returns the case's legacy id (the stub would return
255 & 3); r_ip_funcs_p[1196] stores the activity id it allocates through a0 when it
returns 0 (retail passes sp+6, the id, and sp+7, the reserved auxiliary id: `addi
a0,sp,6` at +0x20a and `addi a0,sp,7` at +0x248, then reads them back).
Observation: R..R+0x500 compared; the 40-byte start block at r_ip_funcs_p[484] (a1 =
sp+8, `addi a1,sp,8` at +0x29a; the body writes args[0..39]) snapshotted; the coex
hook's third argument recorded (`li a2,1; li a1,0; jalr` at +0x318..+0x31c and the
disable path's `li a2,0` at +0x104).
Domain: legacy ids 0..3, or 255 (no legacy set yet), set states 0..3, legacy property
sets (ADV_IND 0x13, ADV_DIRECT_IND 0x15/0x1d, ADV_SCAN_IND 0x12, ADV_NONCONN_IND 0x10)."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_hci_le_set_ext_adv_en_cmd_handler as E

R, ENV, TABLE, PARAMS, CFG = E.R, E.ENV, E.TABLE, E.PARAMS, E.CFG
CFG240 = R + 0x440

EXTRA_COMPARE = ((R, 0x500),)
CALLBACK_MEMORY = {"ip_slot_484": ((1, 40),)}
CALL_ARGS = {"coex_slot_0": 3}


def _lookup(machine, cpu, rv, n, regs):
    cpu.reg_write(rv.UC_RISCV_REG_A0, E._model(machine).get("w54_legacy_id", 0))


CALLBACK_EFFECTS = {"ip_slot_1348": _lookup, "ip_slot_1196": E._free_act}


def _case(base, enable=1, legacy_id=1, env215=0, cfg37=1, states=(1, 1, 0, 0),
          props=0x13, own_addr=0, relaxed=0, hooks=True, rets=None, aux=None):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[E.CMD:E.CMD + 4] = bytes([enable, 0xa5, 0x5a, 0x11])
    arena[E.P_LLM_ENV:E.P_LLM_ENV + 4] = pack("<I", ENV)
    arena[E.P_COEX_HOOKS:E.P_COEX_HOOKS + 4] = pack("<I", E.COEX_TBL if hooks else 0)
    arena[E.PRIV + 14:E.PRIV + 16] = pack("<H", relaxed)
    env = bytearray(0x100)
    env[8:12] = pack("<I", TABLE)
    env[12:18] = bytes([0x01, 0x02, 0x03, 0x04, 0x05, 0x06])
    env[18:24] = bytes([0x71, 0x72, 0x73, 0x74, 0x75, 0xc6])
    env[198], env[215] = 0x7e, env215
    table = bytearray(68 * 4)
    params = bytearray(0x40 * 4)
    for i in range(4):
        s = 68 * i
        table[s:s + 4] = pack("<I", PARAMS + 0x40 * i)
        for off, v in ((40, 0x100 + i), (42, 31), (50, 0x180 + i), (52, 16)):
            table[s + off:s + off + 2] = pack("<H", v)
        table[s + 62], table[s + 64] = 255, states[i]
        q = bytearray(((j * 5 + i * 17) & 0xff) for j in range(0x40))
        q[2:4] = pack("<H", props)
        q[11], q[12] = own_addr, 1
        params[0x40 * i:0x40 * i + 0x40] = q
    cfg = bytearray(16)
    cfg[13] = 4
    cfg240 = bytearray(64)
    cfg240[37] = cfg37
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (PARAMS, bytes(params)),
               (CFG, bytes(cfg)), (CFG240, bytes(cfg240)), (E.CO_NULL, bytes(6))]
    if hooks == "slot_null":
        overlay.append((E.COEX_TBL, bytes(4)))
    model = {"plf_slot_56": CFG, "plf_slot_240": CFG240, "w54_legacy_id": legacy_id,
             "w54_aux": list(aux or [2, 3]), "ip_slot_488": 0, "ip_slot_484": 0,
             "ip_slot_1196": 0, "ip_slot_1240": 0, "mod_slot_0": 0}
    model.update(rets or {})
    return (E.CMD + E.ARENA, 0x200a), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(env215=2),                                   # extended HCI in use -> 12
    dict(cfg37=0),                                    # legacy advertising not allowed -> 12
    dict(enable=2),                                   # bad enable -> 18
    dict(enable=0, legacy_id=255),                    # disable without a legacy set -> 12
    dict(enable=0, legacy_id=255, relaxed=1),         # ... relaxed -> 254
    dict(enable=0, legacy_id=1, states=(0, 1, 0, 0)),             # not enabled -> 12
    dict(enable=0, legacy_id=1, states=(0, 1, 0, 0), relaxed=1),  # ... relaxed -> 254
    dict(enable=0, legacy_id=1, states=(0, 2, 0, 0), rets={"ip_slot_488": 0x0c}),  # stop refused
    dict(enable=0, legacy_id=1, states=(0, 2, 0, 0)),             # stopped, hook (id, 0, 0)
    dict(enable=0, legacy_id=1, states=(0, 2, 0, 0), hooks=False),
    dict(enable=0, legacy_id=1, states=(0, 2, 0, 0), hooks="slot_null"),
    dict(legacy_id=255, states=(1, 1, 1, 1)),                       # no free activity -> 7
    dict(legacy_id=255, aux=[0, 3], states=(0, 1, 0, 0)),          # new legacy set 0, aux 3
    dict(legacy_id=1, states=(0, 2, 0, 0)),                        # already enabled -> 12
    dict(own_addr=1, rets={"mod_slot_0": 1}),                      # random address unset -> 18
    dict(own_addr=1, rets={"mod_slot_0": 0}),                      # random address copied
    dict(own_addr=3, props=0x10),                                  # RPA with random fallback
    dict(props=0x13, states=(1, 1, 1, 1)),                           # no auxiliary activity -> 7
    dict(props=0x15, rets={"ip_slot_1240": 1}),                    # directed peer rejected -> 11
    dict(props=0x1d),                                              # high duty directed
    dict(props=0x12),                                              # scannable undirected
    dict(props=0x10),                                              # non-connectable
    dict(props=0x13, rets={"ip_slot_484": 0x0c}),                  # start refused
    dict(props=0x10, rets={"ip_slot_484": 0x07}),                  # start refused, non-connectable
    dict(props=0x13, hooks=False),                                 # started, no hook table
    dict(props=0x13, hooks="slot_null"),                           # started, hooks[0] NULL
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
