# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shared hand-fixture model for the llm_scan.o HCI scan handlers (libbtdm_app.a, wave57):
f_hci_le_set_scan_param_cmd_handler, f_hci_le_set_ext_scan_param_cmd_handler,
f_hci_le_set_scan_en_cmd_handler and f_hci_le_set_ext_scan_en_cmd_handler.

Model (R = 0x427000, inside the wave57 big-BSS map, zero after the family fill):
  R+0x000 llm env: +8 activity table, +18 random address, [198] privacy, [212] duplicate
          filter flags, [215] HCI version state (1 legacy, 2 extended)
  R+0x100 four 68-byte activities: +0 scan parameter pointer, +40/+42 duration and
          period, [64] state (6 scan configured, 7 scanning, 8 stopping; 0..5 other roles)
  R+0x300 r_plf_funcs_p[56] configuration ([13] = four activities)
  R+0x340 a 16-byte scan parameter block ([0] own address type, [1] filter policy,
          [2], [4] scan type, +6 interval, +8 window), the one each case's activity
          points at; R+0x380 the block r_modules_funcs_p[200] hands out when the
          activity has none
  R+0x3c0 a kept HCI parameter message (header at -12) for the extended parameters
  co_null_bdaddr and sdk_cfg_priv_opts (+14 relaxed-disable bits) at their wave57
          LAYOUT addresses.
r_ip_funcs_p[1196] (free activity) stores the id it allocates through a0 when it
returns 0: CALLBACK_EFFECTS models it (every handler passes &index on the stack and
reads it back). The coexistence hook bt_rf_coex_hooks_p[0](id, kind, enabled): its
third argument is recorded (CALL_ARGS), as the family stub keeps two."""
from struct import pack

from btdm_app_fixtures import activity_free_get, case_memory

ARENA = 0x400000
R = 0x427000
ENV, TABLE, CFG, SCANP, NEWP, KEPT = R, R + 0x100, R + 0x300, R + 0x340, R + 0x380, R + 0x3c0
P_LLM_ENV, P_COEX_HOOKS, PRIV = 4660, 4620, 4696          # wave57 LAYOUT (arena)
CO_NULL = ARENA + 66560
COEX_TBL = 0x424000
CMD = 0x2800

EXTRA_COMPARE = ((R, 0x400),)
CALL_ARGS = {"coex_slot_0": 3}


def _free_act(machine, cpu, rv, n, regs):
    # The retail callee over the case's activity table (bt-audit); the fixed answer below is
    # only for cases that do not model the table and configuration (labelled beyond domain).
    if activity_free_get(machine, cpu, rv, regs, ARENA + P_LLM_ENV):
        return
    if cpu.reg_read(rv.UC_RISCV_REG_A0) == 0:
        model = getattr(machine, "ret_by_cb", None) or {}
        cpu.mem_write(regs[0], bytes([model.get("w57_free", 3)]))


CALLBACK_EFFECTS = {"ip_slot_1196": _free_act}


def case(base, cmd, env215=0, privacy=0, dup=0, states=(0, 0, 0, 0), scan_at=None,
         param_ptr="block", own=0, policy=0, relaxed=0, hooks=True, free=3, rets=None):
    """One case. scan_at: index of the scan activity (its state is states[scan_at]);
    param_ptr: "block" (R+0x340), "kept" (a kept message), or None (no block)."""
    args, mem = base[0]
    arena = bytearray(mem)
    arena[CMD:CMD + len(cmd)] = bytes(cmd)
    arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", ENV)
    arena[P_COEX_HOOKS:P_COEX_HOOKS + 4] = pack("<I", COEX_TBL if hooks else 0)
    arena[PRIV + 14:PRIV + 16] = pack("<H", relaxed)
    env = bytearray(0x100)
    env[8:12] = pack("<I", TABLE)
    env[18:24] = bytes([0x71, 0x72, 0x73, 0x74, 0x75, 0xc6])
    env[198], env[212], env[215] = privacy, dup, env215
    table = bytearray(((j * 9 + 1) & 0xff) for j in range(68 * 4))
    for i in range(4):
        table[68 * i:68 * i + 4] = bytes(4)
        table[68 * i + 64] = states[i]
    for i in (scan_at, free):
        if i is not None and i < 4:
            ptr = {"block": SCANP, "kept": KEPT, None: 0}[param_ptr]
            table[68 * i:68 * i + 4] = pack("<I", ptr)
    scanp = bytearray(16)
    scanp[0], scanp[1], scanp[2], scanp[4] = own, policy, 1, 1
    scanp[6:10] = pack("<HH", 0x60, 0x30)
    cfg = bytearray(16)
    cfg[13] = 4
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (CFG, bytes(cfg)),
               (SCANP, bytes(scanp)), (NEWP, bytes(range(0xa0, 0xb0))),
               (KEPT - 12, bytes(range(0x50, 0x50 + 28))), (CO_NULL, bytes(6))]
    if hooks == "slot_null":
        overlay.append((COEX_TBL, bytes(4)))
    model = {"plf_slot_56": CFG, "w57_free": free, "ip_slot_1196": 0, "mod_slot_200": NEWP,
             "mod_slot_0": 0, "ip_slot_636": 0, "ip_slot_1084": 0}
    model.update(rets or {})
    return (CMD + ARENA, 0x200b), case_memory(arena, overlay, model)
