# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shared hand-fixture builder for the llm_adv.o extended data handlers
(f_hci_le_set_ext_adv_data_cmd_handler, f_hci_le_set_ext_scan_rsp_data_cmd_handler).

Both are kernel command handlers `(uint8_t *cmd, uint32_t opcode)` in wave54
(components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a). The model:

  p_llm_env (arena word, wave54 LAYOUT) -> ENV  (ENV[215] is the HCI command state,
                                                 ENV+8 points at the advertising-set table)
  ENV+8 -> SETS: 68-byte advertising sets, indexed by activity id (retail `li 68; mul`)
  r_ip_funcs_p[1348] = r_llm_adv_hdl_to_id(handle, &params): returns the activity id, or
                       255, and stores the set's parameter block pointer through a1
                       (retail `addi a1,sp,16; jalr` at +0x3e, then `lw a5,16(sp)` before
                       every params access). The wave54 stub returns a0 & 3 and writes
                       nothing, so every generic case reads an uninitialized stack word as
                       `params` and faults; CALLBACK_EFFECTS models the real callee.
  params: the HCI extended advertising parameters as stored by the controller:
          +2 u16 properties, +7..+9 primary interval (24 bit), +10 channel map,
          +21 primary PHY, +22 secondary max skip, +23 secondary PHY
  r_plf_funcs_p[188] maps an exchange-memory offset; the stub returns 0x3fcb0000, so
          the copied data lands at EM (compared through EXTRA_COMPARE).
  bt_rf_coex_hooks_p[1](id, 2, &info): coexistence notification. info is a 12-byte stack
          block (retail stores sp+20 word, sp+24/26 half, sp+28..31 bytes, then
          `addi a2,sp,20` at +0x1fc in the adv-data body), snapshotted from a2.

Domain: handles 0..3 with ids 0..3, operations 0..4 (5 is the out-of-range reject),
fragment preference 0..2 (2 rejected), data lengths 0..252 (252 rejected), set states
0 (idle), 1 (being configured) and 2 (enabled), exchange-memory buffer offsets that are
nonzero 16-bit values, PHYs 1..3. All are values the controller's own HCI parser and
activity manager can present."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
ENV_BUF = 0x425000
ENV = ENV_BUF              # p_llm_env target (the family default)
SETS = ENV_BUF + 0x800     # advertising-set table
PARAMS = ENV_BUF + 0xc00   # per-set parameter blocks, 0x40 apart
EM = 0x3fcb0000
COEX_TBL = 0x424000
P_LLM_ENV = 5804           # wave54 LAYOUT offsets (arena)
P_COEX_HOOKS = 5792
CMD = 0x2800               # bufs[0] of the wave54 generic cases (arg0)

EXTRA_COMPARE = ((ENV_BUF, 0x1000), (EM, 0x200))


def lookup_effect(machine, cpu, rv, n, regs):
    """r_llm_adv_hdl_to_id(handle, &params): the case's id and parameter pointer."""
    model = getattr(machine, "ret_by_cb", None) or {}
    ident = model.get("w54_lookup_id", 0)
    if ident != 255:
        sp_slot = regs[1]
        cpu.mem_write(sp_slot, pack("<I", PARAMS + 0x40 * ident))
    cpu.reg_write(rv.UC_RISCV_REG_A0, ident)


def build(base, layout, scenarios):
    """Yield one case per scenario dict. layout names the set-field offsets."""
    args0, mem0 = base[0]
    for sc in scenarios:
        arena = bytearray(mem0)
        cmd = bytes([sc.get("handle", 1), sc.get("op", 3), sc.get("frag", 0), sc.get("len", 4)])
        data = bytes((0x30 + i * 7) & 0xff for i in range(sc.get("len", 4)))
        arena[CMD:CMD + 4 + len(data)] = cmd + data
        arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", ENV)
        arena[P_COEX_HOOKS:P_COEX_HOOKS + 4] = pack("<I", 0 if sc.get("hooks") == "null" else COEX_TBL)
        env = bytearray(0x100)
        env[8:12] = pack("<I", SETS)
        env[215] = sc.get("env215", 0)
        ident = sc.get("id", 1)
        sets = bytearray(68 * 4)
        for i in range(4):
            sets[68 * i:68 * i + 68] = bytes(((i * 11 + j * 5) & 0x7f) for j in range(68))
            s = 68 * i
            sets[s + layout["state"]] = 0
        if ident != 255:
            s = 68 * ident
            sets[s + layout["state"]] = sc.get("state", 1)
            for field in ("active_buf", "active_len", "pending_buf", "pending_len", "capacity", "coex"):
                if field in layout:
                    value = sc.get(field, {"active_buf": 0x120, "active_len": 9, "pending_buf": 0x240,
                                           "pending_len": 3, "capacity": 251, "coex": 0x5a}[field])
                    sets[s + layout[field]:s + layout[field] + 2] = pack("<H", value)
        params = bytearray(0x40 * 4)
        for i in range(4):
            p = bytearray(((i * 3 + j * 9) & 0xff) for j in range(0x40))
            p[2:4] = pack("<H", sc.get("props", 0x0002) if i == (ident if ident != 255 else 0) else 0)
            p[7:10] = (sc.get("interval", 0x000a20)).to_bytes(3, "little")
            p[10] = sc.get("chmap", 7)
            p[21] = sc.get("phy1", 1)
            p[22] = sc.get("skip", 0)
            p[23] = sc.get("phy2", 2)
            params[0x40 * i:0x40 * i + 0x40] = p
        overlay = [(ENV, bytes(env)), (SETS, bytes(sets)), (PARAMS, bytes(params))]
        if sc.get("hooks") == "slot_null":
            overlay.append((COEX_TBL + 4, bytes(4)))
        rets = {"w54_lookup_id": ident,
                "ip_slot_1344": sc.get("lencheck", 0),
                "ip_slot_212": sc.get("alloc", 0x300),
                "lld_phy_coded_500k_get": sc.get("coded", 0)}
        yield (CMD + ARENA, sc.get("opcode", 0x2037)), case_memory(arena, overlay, rets)
