# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_ext_create_con_cmd_handler (llm_init.o, libbtdm_app.a, wave55).

HCI LE Extended Create Connection: (cmd, opcode) returning 1 when the command is kept
by the new initiator activity. cmd (unpacked): [0] filter policy, [1] own address
type, [2] peer type, +3 peer address, [9] PHY mask, then one 16-byte block per PHY at
+10: scan interval, scan window, interval min, interval max, latency, timeout, CE min,
CE max (u16 each). Port of the flash twin's 24 structured cases
(btdm_flash_cases/f_hci_le_ext_create_con_cmd_handler.json, bt-controller-log.md
"Extended connection creation") to the IRAM body's ROM-table slots.

Model (R = 0x427000, inside the wave55 big-BSS map, zero after the family fill):
  R+0x000 llm env: +8 activity table, +12 public address, +18 random address,
          +29 channel map (5 B), [198] privacy enabled, [215] HCI version state
  R+0x100 four 68-byte activities ([64] state, 5 = initiating; +0 kept command)
  R+0x300 configuration returned by r_plf_funcs_p[56] ([13] = 4 activities)
  g_ble_con_interval_min (wave55 LAYOUT, arena): the controller floor, 6
  co_null_bdaddr (at its wave55 LAYOUT address): six zero bytes
  one_bits: the pinned ROM popcount table (esp32c3_rev3_rom.elf 0x3ff1eeb4: 00 01 01
          02 01 02 02 03), written at the address the wave55 build gives the symbol (a
          stub slot: one_bits and the following rwip_aes_encrypt_sync stub, which this
          body never calls). Without it every case counted PHYs from stub opcodes.
Callee models: r_ip_funcs_p[1196] stores the free activity through a0 (retail passes
sp+6); r_ip_funcs_p[1784] (scheduler request) writes its interval and offset outputs
at +20/+24 of the 32-byte plan; lld_peer_rpa_to_id leaves an identity address as is.
Observation: R..R+0x400 compared; the 32-byte plan at [1784] and the 64-byte initiator
request at [1172] (sp+16..sp+79, see the flash log for the retail structure bounds)
snapshotted; the coexistence hook's third argument recorded.
Three directions stay one-way, the same three the flash twin argues: +0x1d4 (a free
activity already holding a command: the allocator's free-slot invariant, retail
assert 501), +0x33c (`interval <= 3` after `window > 3` and `interval >= window`), and
+0x424 (the own-type switch's assertion arm after the `own_type > 3` reject).
Domain: the HCI ranges the body checks (scan 4..0x4000, intervals floor..3200, latency
0..499, timeout 10..3200) and one value past each bound."""
from struct import pack

from btdm_app_fixtures import activity_free_get, case_memory

ARENA = 0x400000
R = 0x427000
ENV, TABLE, CFG = R, R + 0x100, R + 0x300
P_LLM_ENV, P_COEX_HOOKS, CON_MIN = 5700, 5680, 5688      # wave55 LAYOUT (arena)
CO_NULL = ARENA + 67328
ONE_BITS = 0x2b754
ROM_ONE_BITS = bytes.fromhex("0001010201020203")
COEX_TBL = 0x424000
CMD = 0x2800

EXTRA_COMPARE = ((R, 0x400),)
CALLBACK_MEMORY = {"ip_slot_1784": 32, "ip_slot_1172": 64}
CALL_ARGS = {"coex_slot_0": 3}


def _model(machine):
    return getattr(machine, "ret_by_cb", None) or {}


def _free_act(machine, cpu, rv, n, regs):
    # The retail callee over the case's activity table (bt-audit); the fixed answer below is
    # only for cases that do not model the table and configuration (labelled beyond domain).
    if activity_free_get(machine, cpu, rv, regs, ARENA + P_LLM_ENV):
        return
    if cpu.reg_read(rv.UC_RISCV_REG_A0) == 0:
        cpu.mem_write(regs[0], bytes([_model(machine).get("w55_free", 2)]))


def _plan(machine, cpu, rv, n, regs):
    cpu.mem_write(regs[0] + 20, pack("<II", 0x0600 + 0x40 * n, 0x0020 + n))


CALLBACK_EFFECTS = {"ip_slot_1196": _free_act, "ip_slot_1784": _plan}

PHY = dict(si=0x60, sw=0x30, imin=0x18, imax=0x28, lat=0, to=0xc8, cmin=6, cmax=12)


def _case(base, policy=0, own=0, peer_type=0, mask=1, phys=None, env215=0, privacy=0,
          states=(0, 0, 0, 0), hooks=True, free=2, floor=6, rets=None):
    args, mem = base[0]
    arena = bytearray(mem)
    cmd = bytearray(0x40)
    cmd[0], cmd[1], cmd[2] = policy, own, peer_type
    cmd[3:9] = bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0xce])
    cmd[9] = mask
    for i, ph in enumerate(phys or [{}] * 3):
        p = dict(PHY, **ph)
        cmd[10 + 16 * i:26 + 16 * i] = pack("<8H", p["si"], p["sw"], p["imin"], p["imax"],
                                            p["lat"], p["to"], p["cmin"], p["cmax"])
    arena[CMD:CMD + 0x40] = cmd
    arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", ENV)
    arena[P_COEX_HOOKS:P_COEX_HOOKS + 4] = pack("<I", COEX_TBL if hooks else 0)
    arena[CON_MIN:CON_MIN + 2] = pack("<H", floor)
    env = bytearray(0x100)
    env[8:12] = pack("<I", TABLE)
    env[12:18] = bytes([0x01, 0x02, 0x03, 0x04, 0x05, 0x06])
    env[18:24] = bytes([0x71, 0x72, 0x73, 0x74, 0x75, 0xc6])
    env[29:34] = bytes([0xff, 0xff, 0xff, 0xff, 0x1f])
    env[198], env[215] = privacy, env215
    table = bytearray(68 * 4)
    for i in range(4):
        table[68 * i + 4:68 * i + 10] = bytes([0xee] * 6)
        table[68 * i + 64] = states[i]
    cfg = bytearray(16)
    cfg[13] = 4
    overlay = [(ENV, bytes(env)), (TABLE, bytes(table)), (CFG, bytes(cfg)),
               (CO_NULL, bytes(6)), (ONE_BITS, ROM_ONE_BITS)]
    if hooks == "slot_null":
        overlay.append((COEX_TBL, bytes(4)))
    model = {"plf_slot_56": CFG, "w55_free": free, "ip_slot_1240": 0, "mod_slot_0": 0,
             "ip_slot_1196": 0, "ip_slot_1784": 0, "ip_slot_1172": 0}
    model.update(rets or {})
    return (CMD + ARENA, 0x2043), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(env215=1),                                            # legacy HCI in use -> 12
    dict(states=(0, 0, 5, 0)),                                 # initiator already active -> 12
    dict(mask=1),                                              # public address, 1M start
    dict(own=1, mask=5, privacy=1, phys=[{}, dict(si=0x90, sw=0x48)]),   # random, 1M + coded
    dict(mask=5, phys=[dict(si=0x30, sw=0x30), dict(si=0x30, sw=0x20)]),  # overlapping windows
    dict(policy=1, mask=7, phys=[{}, {}, dict(si=0x40, sw=0x10)]),       # three PHYs
    dict(mask=5, phys=[dict(si=0x50, sw=0x28), dict(si=0x50, sw=0x28)]),  # intervals = combined windows
    dict(mask=3, phys=[{}, dict(imin=0x30, imax=0x50)]),       # 1M + 2M, no scan on 2M
    dict(policy=0, rets={"ip_slot_1240": 1}),                  # peer already connected -> 11
    dict(policy=1, rets={"ip_slot_1240": 1}),                  # filter list: no peer check
    dict(own=1, rets={"mod_slot_0": 1}),                       # random address unset -> 18
    dict(own=3, privacy=1),                                    # RPA, random fallback
    dict(own=2),                                               # RPA, public fallback
    dict(own=4),                                               # bad own type -> 18
    dict(peer_type=2),                                         # bad peer type -> 18
    dict(mask=8),                                              # bad PHY mask -> 18
    dict(states=(1, 1, 1, 1)),                                 # no free activity -> 7 (retail answer, bt-audit)
    dict(mask=5, rets={"ip_slot_1784": [0, 1]}),               # second scheduler request rejected -> 59
    dict(rets={"ip_slot_1172": 0x0c}),                         # controller start rejected -> 3
    dict(phys=[dict(cmin=2, cmax=3)]),                         # minimum duration raised to 5
    dict(phys=[dict(imin=0x8, imax=0x8, cmin=40, cmax=50)], floor=6),  # durations clamped
    dict(phys=[dict(imax=0x28, lat=3, to=0x32)]),              # timeout at the integer threshold
    dict(phys=[dict(imax=0x28, lat=3, to=0x31)]),              # timeout below the threshold -> 18
    dict(phys=[dict(imin=5)], floor=6),                        # interval below floor -> 18
    dict(phys=[dict(imax=3201)]),                              # interval above 3200 -> 18
    dict(phys=[dict(to=3201)]),                                # timeout above limit -> 18
    dict(phys=[dict(to=9)]),                                   # timeout below 10 -> 18
    dict(phys=[dict(lat=500)]),                                # latency above 499 -> 18
    dict(phys=[dict(imin=0x30, imax=0x20)]),                   # interval max below min -> 18
    dict(phys=[dict(cmin=12, cmax=6)]),                        # CE max below min -> 18
    dict(phys=[dict(si=0x20, sw=0x30)]),                       # window above interval -> 18
    dict(phys=[dict(si=0x20, sw=3)]),                          # window below 4 -> 18
    dict(hooks=False),                                         # no hook table
    dict(hooks="slot_null"),                                   # hooks[0] NULL
    dict(states=(5, 0, 0, 0)),                                 # first activity initiating -> 12
    dict(free=3, states=(1, 1, 1, 0)),                         # last activity free
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
