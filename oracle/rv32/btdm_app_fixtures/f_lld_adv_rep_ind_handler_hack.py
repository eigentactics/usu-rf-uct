# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_lld_adv_rep_ind_handler_hack (llm_scan.o, libbtdm_app.a, wave57).

Kernel handler for LLD_ADV_REP_IND: (msgid, param). param is the LLD advertising
report; the handler resolves addresses, applies the duplicate filter and flow control,
builds an HCI LE (extended/direct) advertising report and sends it, then frees the RX
buffer. Port of the flash twin's `_ari_case` fixture (btdm_flash_fixtures.py), with the
IRAM body's ROM-table slots.

Model (all at R = 0x427000, inside the wave57 big-BSS map, zero after the family fill):
  R+0x000 report (48 B): [0],[1] flags, +2 u16 RAL pointer, +4 advertiser address,
          +10 target address, +16 u16 ADI, [18] ADI present, [19], [20] activity id,
          [21] properties, [22] data status, [23] advertiser type, [24] target type,
          [25],[26] rates, [27], [28] RSSI, +30 u16 interval, [32] data length,
          +34 u16 RX buffer, +36 data pointer, [40] data offset
  R+0x080 llm env: +8 activity table, +12 local address, +200 s16 RSSI correction,
          [212] duplicate-filter state, [215] HCI version state (1 legacy, 2 extended)
  R+0x200 activity table (68 B entries, word 0 -> activity), R+0x300 activity
          ([0] own address type, [1] filter policy), R+0x380 scan configuration
          ([8] mesh duplicate exception), R+0x400 payload bytes
  R+0x600.. event buffers handed out by r_ke_msg_alloc (r_modules_funcs_p[200]),
          one per allocation, 0x100 apart (retail allocation sizes: `li a3,18` at
          +0x3d2, 43 and 256 for the legacy and extended reports)
  co_rate_to_phy / adv_evt_prop2type: the pinned ROM bytes (esp32c3_rev3_rom.elf at
          0x3ff1f6b0 and 0x3ff1f768), at their wave57 LAYOUT addresses.
  r_plf_funcs_p[188] (exchange-memory address of an offset): modelled as EM + offset,
          so the resolving-list entry at RAL offset `ral` lies at EM + ral.

Observation added: EXTRA_COMPARE covers the env (the body updates [212]) and the event
buffers. CALLBACK_MEMORY snapshots the event at each r_ip_funcs_p[140] send (256 B, the
largest allocation) and the 6-byte advertiser address the filters receive on the stack
(memcpy length 6; `addi a0,sp,32` before llm_adv_reports_list_remove at +0x53a).
CALL_ARGS: llm_adv_reports_list_remove takes six arguments; retail sets a4 (ADI & 0xfff,
+0x52c..+0x52e) and a5 (interval, `lhu a5,30` at +0x530) before the call at +0x53c, and
the family stub records four.

lld_priv_rpa_res(rpa, target, &ral) returns nonzero when the RPA resolves and then
stores the matching resolving-list entry offset through a2: CALLBACK_EFFECTS models it.
Domain: activity id 0, RAL offsets 0x0c60 + 52k, legacy and extended property sets,
data status 0..3 (the LLD field is two bits; one labelled case uses 4 to reach the
retail assertion at +0x63c, (status << 5) & ~0x60), lengths
0..240, rates 0..2 for the primary PHY (rate 1, 2M, is not a legal primary PHY: the
retail assertion case is labelled beyond-domain)."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
REPORT, ENV, ACT_TBL, ACT, SCFG, DATA, EVT = (R, R + 0x80, R + 0x200, R + 0x300,
                                              R + 0x380, R + 0x400, R + 0x600)
EM = 0x3fcc0000
P_LLM_ENV = 4660                        # wave57 LAYOUT (arena offsets)
PROP2TYPE = ARENA + 65536
RATE2PHY = ARENA + 66816
ROM_RATE2PHY = bytes.fromhex("0102030300000000")
ROM_PROP2TYPE = bytes.fromhex("00000000000000000000000000000000030002000001000000000404a0f0cd3f")

EXTRA_COMPARE = ((ENV, 0x100), (EVT, 0x300))
CALLBACK_MEMORY = {
    "ip_slot_140": 256,
    "ip_slot_1312": ((0, 6),),
    "ip_slot_1328": ((1, 6),),
    "ip_slot_1332": ((1, 6),),
    "llm_adv_reports_list_remove": ((0, 6),),
}
CALL_ARGS = {"llm_adv_reports_list_remove": 6}


def _rpa_res(machine, cpu, rv, n, regs):
    model = getattr(machine, "ret_by_cb", None) or {}
    value = model.get("lld_priv_rpa_res", 0)
    if value:
        cpu.mem_write(regs[2], pack("<H", model.get("w57_rpa_ral", 0x0c60)))
    cpu.reg_write(rv.UC_RISCV_REG_A0, value)


def _em_address(machine, cpu, rv, n, regs):
    cpu.reg_write(rv.UC_RISCV_REG_A0, EM + (regs[0] & 0xffff))


CALLBACK_EFFECTS = {"lld_priv_rpa_res": _rpa_res, "plf_slot_188": _em_address}


def _case(base, r0=0, r1=0, ral=0, r18=0, r19=0, props=0, status=0, adv_type=0,
          tgt_type=0, rate25=0, rate26=0, rssi=0xd0, interval=16, dlen=8, doff=0,
          r9=0, r15=0, act0=0, act1=0, env212=0, env215=2, rflags=0, cfg8=0,
          rpa_res=0, rpa_ral=None, fc_chk=0, fc_upd=0, dup_chk=0, mesh_chk=0,
          correction=-20):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", ENV)
    rep = bytearray(48)
    rep[0], rep[1] = r0, r1
    rep[2:4] = pack("<H", ral)
    rep[4:10] = bytes([0x11, 0x22, 0x33, 0x44, 0x55, r9])
    rep[10:16] = bytes([0x66, 0x77, 0x88, 0x99, 0xaa, r15])
    rep[16:18] = pack("<H", 0x3123)
    rep[18], rep[19], rep[20] = r18, r19, 0
    rep[21], rep[22], rep[23], rep[24] = props, status, adv_type, tgt_type
    rep[25], rep[26], rep[27], rep[28] = rate25, rate26, 0x7f, rssi
    rep[30:32] = pack("<H", interval)
    rep[32] = dlen
    rep[34:36] = pack("<H", 0x40)
    rep[36:40] = pack("<I", DATA)
    rep[40] = doff
    env = bytearray(256)
    env[8:12] = pack("<I", ACT_TBL)
    env[12:18] = bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0xff])
    env[200:202] = pack("<h", correction)
    env[212] = env212
    env[215] = env215
    act = bytearray(16)
    act[0], act[1] = act0, act1
    scfg = bytearray(16)
    scfg[8] = cfg8
    entry = bytearray(64)
    entry[0:2] = pack("<H", rflags)
    entry[18:24] = bytes([1, 2, 3, 4, 5, 6])
    entry[24:30] = bytes([7, 8, 9, 10, 11, 12])
    entry[46:52] = bytes([13, 14, 15, 16, 17, 18])
    ral_at = ral if ral else 0x0c60
    overlay = [(REPORT, bytes(rep)), (ENV, bytes(env)), (ACT_TBL, pack("<I", ACT)),
               (ACT, bytes(act)), (SCFG, bytes(scfg)), (DATA, bytes((i * 7 + 3) & 0xff for i in range(256))),
               (EVT, bytes((0xe0 + i) & 0xff for i in range(0x300))),
               (EM + 0x0c60, bytes(52 * 2)), (EM + ral_at, bytes(entry)),
               (PROP2TYPE, ROM_PROP2TYPE), (RATE2PHY, ROM_RATE2PHY)]
    rets = {"lld_priv_rpa_res": rpa_res, "w57_rpa_ral": rpa_ral if rpa_ral is not None else ral_at,
            "ip_slot_1328": fc_chk, "ip_slot_1332": fc_upd, "ip_slot_1312": dup_chk,
            "llm_scan_check_mesh_adv_data": mesh_chk, "ip_slot_2340": SCFG,
            "mod_slot_200": [EVT, EVT + 0x100, EVT + 0x200]}
    return (0x0f05, REPORT), case_memory(arena, overlay, rets)


SCENARIOS = [
    dict(adv_type=255, fc_chk=1, dlen=8),             # anonymous, flow control drops
    dict(adv_type=255, fc_chk=1, dlen=0),             # ... no RX data to free
    dict(fc_upd=1),                                   # second flow-control check drops
    dict(env215=1, props=0x13, dlen=12),              # legacy ADV_IND report
    dict(env215=1, props=0x10, dlen=31),              # legacy non-connectable, full data
    dict(env215=1, props=0x1b, dlen=0, rssi=0x10),    # legacy scan response, no data
    dict(props=4, r19=1, r0=0, r1=1, ral=0x0c60, rflags=0x8b, rpa_res=1, adv_type=1,
         r9=0x40, tgt_type=1, r15=0x40),              # RPA resolved, identity copied
    dict(props=4, r19=1, r0=0, r1=1, ral=0, rpa_res=1, rpa_ral=0x0c94),  # resolves to entry 1
    dict(props=4, r19=1, r0=0, r1=1, ral=0, rpa_res=0),   # does not resolve
    dict(props=4, r19=1, r0=1, r1=1, ral=0x0c60, rflags=0x8b, rpa_res=0, adv_type=1,
         r9=0x40, tgt_type=1, r15=0x00),
    dict(props=0, ral=0x0c60, rflags=0x80, adv_type=1, r9=0x00),
    dict(props=0, ral=0x0c60, rflags=0x88, adv_type=1, r9=0x40),   # peer RPA, random static type
    dict(props=0, ral=0x0c94, rflags=0x0a, adv_type=0),            # second entry, identity only
    dict(props=0, ral=0x0c60, rflags=0x00),
    dict(props=6, r1=0, ral=0x0c60, rflags=0x09, adv_type=1, r9=0x40),  # directed scannable
    dict(props=4, r1=1, act0=1, tgt_type=1, r15=0x40),             # target is us, random
    dict(props=4, r1=1, act0=0, tgt_type=0, r15=0x00),             # target is us, public
    dict(props=4, r1=0, tgt_type=1, r15=0x40, act1=1),             # unresolved RPA target, dropped
    dict(props=4, r1=0, tgt_type=1, r15=0x40, act1=2, env215=1),   # ... kept: direct report
    dict(props=4, r1=0, tgt_type=1, r15=0x40, act1=2, env215=2),   # ... kept: extended report
    dict(props=4, r1=0, tgt_type=1, r15=0xc0, env215=1, dlen=10),  # static random target
    dict(props=4, r1=0, tgt_type=0, r15=0x40, env215=2),           # public target
    dict(props=4, r1=0, tgt_type=0, r15=0x40, env215=1),           # ... legacy report
    dict(rate25=1),                                   # 2M primary PHY: retail asserts (beyond domain)
    dict(env212=1 | (1 << 2)),                        # 1M: previous state "not duplicate"
    dict(env212=1 | (2 << 2)),                        # 1M: previous state "duplicate"
    dict(rate25=2, env212=1 | (1 << 4)),              # coded: previous state "not duplicate"
    dict(rate25=2, env212=1 | (2 << 4), status=1),    # coded duplicate, more data pending
    dict(env212=1, env215=2, cfg8=1, props=16),       # mesh exception: legacy
    dict(env212=1, env215=2, cfg8=1, props=0, status=0, dlen=8, mesh_chk=1),
    dict(env212=1, env215=2, cfg8=1, props=0, status=0, dlen=4, mesh_chk=1),   # too short for mesh
    dict(env212=1, env215=2, cfg8=1, props=0, status=1, dlen=8, mesh_chk=1),   # incomplete: no mesh check
    dict(env212=1, env215=2, cfg8=1, props=0, status=0, dlen=8, mesh_chk=0, dup_chk=1),
    dict(env212=1 | 0x40, env215=2, cfg8=0, props=0, status=0, dlen=8, r18=1, dup_chk=0),
    dict(env212=1, env215=2, cfg8=1, props=0, status=0, dlen=4, r18=1, dup_chk=0),
    dict(env212=1, env215=2, cfg8=1, props=0, status=1, dlen=8, r18=1, dup_chk=0),
    dict(env212=1, env215=2, cfg8=1, props=0, status=1, dlen=8, r18=1, dup_chk=1),
    dict(env212=1, env215=2, cfg8=0, props=0, status=2, dlen=8, r18=1, dup_chk=0),
    dict(env212=1, env215=2, cfg8=0, props=0, status=2, dlen=8, r18=0, dup_chk=0),
    dict(env212=1, env215=2, cfg8=0, props=0, status=2, dlen=8, r18=1, dup_chk=1),
    dict(env212=1, env215=1, cfg8=1, props=0, status=0, dlen=8),  # legacy HCI: no mesh check
    dict(env215=2, dlen=240, status=0, r18=1),        # two fragments (229 + 11)
    dict(env215=2, dlen=229, status=0, doff=7),       # exactly one full fragment
    dict(env215=2, dlen=230, status=2, rate26=2, correction=35),  # truncated, two fragments
    dict(env215=2, dlen=10, status=4),                # status outside 2 bits: retail asserts (beyond domain)
    dict(env215=2, dlen=0, status=0, props=0x1d),     # extended, empty data
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
