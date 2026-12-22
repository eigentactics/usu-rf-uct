# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_ext_adv_en_cmd_handler (llm_adv.o, lib_esp32c3_family, wave54).

HCI LE Set Extended Advertising Enable: (cmd, opcode). cmd is the controller's unpacked
command: [0] enable, [1] number of sets, [2 + i] handle i (replaced in place by the
activity id), u16 duration i at +12 + 2i, [32 + i] max events i.

Model (R = 0x427000, inside the wave54 big-BSS map, zero after the family fill):
  R+0x000 llm env: +8 set table, [198] TX power default, [214] sets being stopped,
          [215] HCI version state
  R+0x100 4 advertising sets of 68 B: +0 parameter block pointer, +4 address (6 B),
          +40/+42/+44 data buffer/length/pending, +50/+52/+54 scan response
          buffer/length/pending, [60] SID, [61] periodic set id, [62] auxiliary set id,
          [64] state (0 idle, 1 configured, 2 enabled, 3 stopping, 4 auxiliary,
          11 periodic configured, 12 periodic enabled)
  R+0x300 parameter blocks (0x40 apart): +2 u16 properties, [7..9] interval, [10]
          channel map, [11] own address type, [12] peer type, +13 peer address,
          [19] filter policy, [20] TX power, [21] primary PHY, [22] skip, [23] secondary
          PHY, [24] SID, [25] notification; for periodic sets +2/+4 interval, +6 props
  R+0x400 configuration returned by r_plf_funcs_p[56] ([13] = number of sets, 4)
  co_null_bdaddr (wave54 LAYOUT 0x410800): six zero bytes, as in the controller.

Callee models (CALLBACK_EFFECTS):
  r_ip_funcs_p[1348] handle -> activity id (`lbu a0,2(entry); li a1,0; jalr` at +0x138):
          the case's map, 255 for an unknown handle (the stub returns handle & 3);
  r_ip_funcs_p[1196] (a free activity id for the auxiliary set) stores the id it
          allocates in byte 0 of its argument block when it returns 0 (retail reads
          `lbu` of sp+72 / sp+40 after the call and passes it to link_aux_set);
  r_ip_funcs_p[1784] (schedule request, block at sp+40) fills its output words at +20
          and +24, which the body copies into the periodic parameters.
Observation: EXTRA_COMPARE covers R..R+0x500. CALLBACK_MEMORY snapshots the 40-byte
start block at r_ip_funcs_p[484] (a1 = sp+72, `addi a1,sp,72` at +0x41a; the body
writes start[0..39]), the 20 input bytes of the schedule block at [1784] (`addi
a0,sp,40` at +0x512; inputs at +0..+19) and the 13-byte periodic block at [776]
(a1 = sp+24, `addi a1,sp,24` at +0x520; period[0..12]). CALL_ARGS records the third
argument of the coexistence hook bt_rf_coex_hooks_p[0] (`li a2,0; li a1,2; mv a0,s2;
jalr` at +0xfc..+0x102), which the family stub drops.
Infeasible directions: +0x2c4 `bltu s4,s3` (free sets < needed after the free-set
scan) is reached only when the set-limit check at +0x2be ends the scan, and every path
there has just tested free < needed at +0x26c (or starts with free = 0 < needed), so it
is always taken. The NULL test of the enabled set's parameter pointer at +0x314
(`lw a5,0(a3); beqz a5`) can only be taken with a NULL pointer, but the validation loop
has already loaded the properties through that pointer for every entry being enabled
(`lhu` of params+2 after +0x138), and a NULL pointer faults there in retail.
Domain: handles 0..3 (240 is the reserved-range reject) mapped to ids 0..3, up to four
sets, durations 0..0xffff, states and property combinations the activity manager sets."""
from struct import pack

from btdm_app_fixtures import activity_free_get, case_memory

ARENA = 0x400000
R = 0x427000
ENV, TABLE, PARAMS, CFG = R, R + 0x100, R + 0x300, R + 0x400
P_LLM_ENV, P_COEX_HOOKS, PRIV = 5804, 5792, 5824     # wave54 LAYOUT (arena)
CO_NULL = ARENA + 67584
COEX_TBL = 0x424000
CMD = 0x2800

EXTRA_COMPARE = ((R, 0x500),)
CALLBACK_MEMORY = {"ip_slot_484": ((1, 40),), "ip_slot_1784": ((0, 20),),
                   "ip_slot_776": ((1, 13),)}
CALL_ARGS = {"coex_slot_0": 3}


def _model(machine):
    return getattr(machine, "ret_by_cb", None) or {}


def _lookup(machine, cpu, rv, n, regs):
    ids = _model(machine).get("w54_ids", {})
    cpu.reg_write(rv.UC_RISCV_REG_A0, ids.get(str(regs[0] & 0xff), regs[0] & 3))


def _free_act(machine, cpu, rv, n, regs):
    # The retail callee over the case's activity table (bt-audit); the scripted answer below is
    # only for cases that do not model the table and configuration (labelled beyond domain).
    if activity_free_get(machine, cpu, rv, regs, ARENA + P_LLM_ENV):
        return
    if cpu.reg_read(rv.UC_RISCV_REG_A0) == 0:
        aux = _model(machine).get("w54_aux", [3])
        cpu.mem_write(regs[0], bytes([aux[min(n, len(aux) - 1)]]))


def _plan(machine, cpu, rv, n, regs):
    cpu.mem_write(regs[0] + 20, pack("<II", 0x1230, 0x0456))


CALLBACK_EFFECTS = {"ip_slot_1348": _lookup, "ip_slot_1196": _free_act, "ip_slot_1784": _plan}


def _case(base, enable=1, handles=(1,), durations=None, max_events=None, env215=0,
          env214=0, states=(1, 1, 1, 1), props=(0x13, 0x13, 0x13, 0x13), fields=None,
          per_id=(255, 255, 255, 255), aux_id=(255, 255, 255, 255), own_addr=(0, 0, 0, 0),
          ids=None, relaxed=0, hooks=True, rets=None, aux=None, raw0=None, null_params=()):
    args, mem = base[0]
    arena = bytearray(mem)
    cmd = bytearray(0x40)
    cmd[0], cmd[1] = enable, len(handles)
    if raw0 is not None:
        cmd[0:2] = pack("<H", raw0)
    for i, h in enumerate(handles):
        cmd[2 + i] = h
        cmd[12 + 2 * i:14 + 2 * i] = pack("<H", (durations or [100] * 10)[i])
        cmd[32 + i] = (max_events or [0] * 10)[i]
    arena[CMD:CMD + 0x40] = cmd
    arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", ENV)
    arena[P_COEX_HOOKS:P_COEX_HOOKS + 4] = pack("<I", COEX_TBL if hooks else 0)
    arena[PRIV + 14:PRIV + 16] = pack("<H", 2 if relaxed else 0)
    env = bytearray(0x100)
    env[8:12] = pack("<I", TABLE)
    env[198], env[214], env[215] = 0x7f, env214, env215
    table = bytearray(68 * 4)
    params = bytearray(0x40 * 4)
    for i in range(4):
        s = 68 * i
        p = PARAMS + 0x40 * i
        table[s:s + 4] = pack("<I", 0 if i in null_params else p)
        table[s + 4:s + 10] = bytes([0xc1 + i, 0x22, 0x33, 0x44, 0x55, 0xc6])
        for off, v in ((40, 0x100 + i), (42, 31), (44, 0), (50, 0x180 + i), (52, 16), (54, 0)):
            table[s + off:s + off + 2] = pack("<H", v)
        table[s + 60], table[s + 61], table[s + 62], table[s + 64] = 5 + i, per_id[i], aux_id[i], states[i]
        q = bytearray(((j * 5 + i * 17) & 0xff) for j in range(0x40))
        q[2:4] = pack("<H", props[i])
        q[11] = own_addr[i]
        q[12] = 1
        q[21], q[22], q[23] = 1, 0, 2
        q[4:8] = pack("<HH", 0x40 + i, 0x80 + i) if states[i] in (11, 12) else q[4:8]
        params[0x40 * i:0x40 * i + 0x40] = q
    for (i, off), v in (fields or {}).items():
        if off in (64, 60, 61, 62):
            table[68 * i + off] = v
        else:
            table[68 * i + off:68 * i + off + 2] = pack("<H", v)
    cfg = bytearray(16)
    cfg[13] = 4
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (PARAMS, bytes(params)),
               (CFG, bytes(cfg)), (CO_NULL, bytes(6))]
    if hooks == "slot_null":
        overlay.append((COEX_TBL, bytes(4)))           # hook table present, hooks[0] NULL
    model = {"plf_slot_56": CFG, "w54_ids": {str(k): v for k, v in (ids or {}).items()},
             "w54_aux": list(aux or [3]), "ip_slot_488": 0, "ip_slot_484": 0,
             "ip_slot_1196": 0, "ip_slot_1784": 0, "ip_slot_776": 0, "ip_slot_1344": 0,
             "ip_slot_1240": 0, "mod_slot_0": 0, "ip_slot_1364": 0x2c}
    model.update(rets or {})
    return (CMD + ARENA, 0x2039), case_memory(arena, overlay, model)


# props bits: 1 connectable, 2 scannable, 4 directed, 8 high duty, 16 legacy.
SCENARIOS = [
    dict(env215=1),                                          # HCI version clash -> 12
    dict(enable=2),                                          # bad enable -> 18
    dict(raw0=1, handles=()),                                # enable with no sets -> 18
    dict(enable=0, handles=(), env214=1),                    # disable all while stopping -> 2
    dict(enable=0, handles=(), states=(2, 0, 2, 2), rets={"ip_slot_488": [0, 1, 0]}),  # disable all
    dict(enable=0, handles=(), states=(2, 2, 0, 0), rets={"ip_slot_488": [1, 1]}),     # none stoppable
    dict(enable=0, handles=(), states=(2, 0, 0, 0), hooks=False),                       # no coex hooks
    dict(handles=(240,)),                                    # reserved handle -> 18
    dict(handles=(1,), ids={1: 255}),                        # unknown handle -> 66
    dict(fields={(1, 44): 0x200}),                           # data pending -> 18
    dict(fields={(1, 54): 0x200}),                           # scan response pending -> 18
    dict(props=(0, 0x02, 0, 0), fields={(1, 52): 0}),        # scannable, no response data -> 12
    dict(props=(0, 0x02, 0, 0)),                             # scannable with response data
    dict(props=(0, 0x01, 0, 0), rets={"ip_slot_1344": 1}),   # connectable data too long -> 18
    dict(props=(0, 0x05, 0, 0), rets={"ip_slot_1240": 1}),   # directed peer rejected -> 11
    dict(props=(0, 0x0d, 0, 0), durations=[0]),              # high duty, zero duration -> 18
    dict(props=(0, 0x0d, 0, 0), durations=[129]),            # high duty, too long -> 18
    dict(props=(0, 0x0d, 0, 0), durations=[128], states=(0, 1, 1, 1)),  # high duty, legal
    dict(own_addr=(0, 1, 0, 0), rets={"mod_slot_0": 1}),     # random address unset -> 18
    dict(own_addr=(0, 1, 0, 0), rets={"mod_slot_0": 0}),     # random address set
    dict(enable=0, handles=(1,), states=(1, 1, 1, 1)),       # disable a set that is not enabled -> 12
    dict(enable=0, handles=(1,), states=(1, 1, 1, 1), relaxed=1),       # ... relaxed: skipped
    dict(enable=0, handles=(1, 2), states=(0, 2, 2, 0)),     # disable one of two enabled sets
    dict(enable=0, handles=(1,), states=(0, 2, 0, 0)),       # disable the last enabled set
    dict(enable=0, handles=(1,), states=(0, 2, 0, 0), rets={"ip_slot_488": 1}),  # stop refused
    dict(handles=(1, 2), props=(0, 0x13, 0x13, 0), states=(1, 1, 1, 1)),  # two connectable, no free set -> 7
    dict(handles=(1,), props=(0, 0x13, 0, 0), states=(0, 1, 1, 1)),       # connectable, one free set
    dict(handles=(1,), props=(0, 0x10, 0, 0), states=(1, 1, 1, 1)),       # legacy non-connectable
    dict(handles=(1,), states=(0, 2, 0, 0), aux_id=(255, 255, 255, 255)),  # already enabled: aux allocated
    dict(handles=(1,), states=(0, 2, 0, 0), aux_id=(255, 0, 255, 255)),    # ... aux set idle
    dict(handles=(1,), states=(0, 2, 1, 0), aux_id=(255, 2, 255, 255)),    # ... aux set busy
    dict(handles=(1,), states=(0, 2, 0, 0), rets={"ip_slot_1196": 9}),     # ... aux allocation fails (bt-audit: the retail model answers 0)
    dict(handles=(1,), props=(0, 0x00, 0, 0), states=(0, 2, 0, 0)),        # enabled, not connectable
    dict(handles=(1,), props=(0, 0x10, 0, 0), states=(1, 1, 1, 1), max_events=[7],
         durations=[300]),                                   # start: legacy block fields
    dict(handles=(1,), props=(0, 0x04, 0, 0), states=(1, 1, 1, 1)),        # directed non-connectable
    dict(handles=(1,), props=(0, 0x13, 0, 0), states=(0, 1, 0, 0), rets={"ip_slot_484": 0x0c}),  # start fails
    dict(handles=(1,), props=(0, 0x13, 0, 0), states=(0, 1, 0, 0), rets={"ip_slot_1196": 7}),    # no aux set (bt-audit: the retail model answers 0)
    dict(handles=(1,), props=(0, 0x00, 0, 0), states=(1, 1, 11, 1), per_id=(255, 2, 255, 255)),  # periodic start
    dict(handles=(1,), props=(0, 0x00, 0, 0), states=(1, 1, 11, 1), per_id=(255, 2, 255, 255),
         rets={"ip_slot_1784": 1}),                          # periodic schedule refused
    dict(handles=(1,), props=(0, 0x00, 0, 0), states=(1, 1, 11, 1), per_id=(255, 2, 255, 255),
         rets={"ip_slot_776": 3}),                           # periodic start refused
    dict(handles=(1,), props=(0, 0x00, 0, 0), states=(1, 1, 11, 1), per_id=(255, 2, 255, 255),
         hooks=False),                                       # periodic, no coex hooks
    dict(handles=(1,), props=(0, 0x00, 0, 0), states=(1, 1, 1, 1), per_id=(255, 2, 255, 255)),   # periodic set not ready
    dict(handles=(1,), props=(0, 0x00, 0, 0), states=(1, 1, 11, 1), per_id=(255, 9, 255, 255)),  # periodic id out of range
    dict(handles=(1,), props=(0, 0x02, 0, 0), states=(1, 1, 11, 1), per_id=(255, 2, 255, 255)),  # scannable: no periodic
    dict(enable=0, handles=(), states=(2, 0, 0, 0), hooks="slot_null"),  # disable all, hooks[0] NULL
    dict(handles=(1,), props=(0, 0x00, 0, 0), states=(1, 1, 11, 1), per_id=(255, 2, 255, 255),
         hooks="slot_null"),                                 # periodic, hooks[0] NULL
    dict(enable=0, handles=(1,), states=(0, 2, 0, 0), hooks=False),       # last set, no hook table
    dict(enable=0, handles=(1,), states=(0, 2, 0, 0), hooks="slot_null"), # last set, hooks[0] NULL
    dict(handles=(0, 1, 2), props=(0x10, 0x00, 0x13, 0), states=(1, 2, 1, 0), durations=[10, 20, 30],
         max_events=[1, 2, 3]),                              # three sets, mixed
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
