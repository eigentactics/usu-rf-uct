# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_con_evt_start_cbk (lld_con.o, libbtdm_app.a, wave56).

(env): the connection-event start callback. It advances the event counter, then
read-modify-writes the link's control structure (CS, exchange memory at
r_plf_funcs_p[47](0x400) + 90 * link): CS+0 bit 7 and bit 6 (the two PTI bits from
r_modules_funcs_p[480]), CS+22 bits 0..5 (the next data channel, channel selection #1),
CS+38 bits 0..4 (the last channel-map byte at a map-update instant) and CS+4 bits 2..3 and
0..1 (the PHYs at a PHY-update instant). Each keeps the CS's other bits.

verifier-audit-02 section-btlld (P3): exchange memory was zero in every earlier case, so
the bits each update must keep were always 0 and an update that cleared the whole halfword
was invisible. Here the EM base is an arena block (compared like the rest of the arena;
plf_slot_188 returns it through ret_by_cb), and each link's CS holds what r_lld_con_start programs (lld_con.o, and
baseline r_lld_con_start.c, which is accepted against it):
  CS+0  = format (2 + role: 2 master, 3 slave) | PTI a << 7 | PTI b << 6 (the coexistence
          configuration bits 8..10 come from rwip_coex_cfg[0], 0 in the ROM table);
  CS+2  = link | 0x800;            CS+4  = 0x1100 | rate << 2 | other rate;
  CS+12..+18 access address, CRC init, window size;
  CS+22 = 0x8000 | (hop & 31) << 8 | selection << 14 | current channel (0..36);
  CS+26 = sdk_cfg_priv_opts[26];   CS+34/+36/+38 = channel-map byte pairs (map bytes 0..4,
          then the hop increment in the high byte of +38);   CS+40 = 251, CS+42 = 0.
The environment (156 bytes, r_lld_con_start's allocation) carries what the update paths
read: +142 link, +124/+126 event counter and step, +128 channel, +141 hop, +132 flags (bit 0
slave, bit 4 set at start, bit 9 = channel selection #1), +76 window, +68/+70 instant and
pending procedure (2 channel map, 3 PHY), +52..+56 the new map or PHYs, +4/+8/+16 timing,
+22 priority.

Domain: links 0..2, roles master/slave, rates 0..3, channels 0..36, hop 5..16, a map
update (map bytes with byte 4 <= 0x1f) and a PHY update (PHY codes 1..2) at their instant."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
ENV = ARENA + 0x2800        # the argument (bufs[0] of the generic cases)
EM_CS = ARENA + 0x3200      # r_plf_funcs_p[47](0x400) for these cases (ret_by_cb): CS of link n at + 90 n


def _pti(machine, cpu, rv, n, regs):
    """r_modules_funcs_p[480](type, link, &a, &b) stores the link's two PTI bits through a2
    and a3 (r_lld_con_start's fixture models the same callee). Only these cases carry the
    "w56_pti" marker; earlier cases are untouched."""
    model = getattr(machine, "ret_by_cb", None) or {}
    if "w56_pti" in model:
        a, b = model["w56_pti"]
        cpu.mem_write(regs[2], bytes([a]))
        cpu.mem_write(regs[3], bytes([b]))


CALLBACK_EFFECTS = {"mod_slot_480": _pti}


def _cs(link, role, rate, other, hop, sel, channel, a, b, mapb=(0xff, 0xff, 0xff, 0xff, 0x1f)):
    cs = bytearray(90)
    cs[0:2] = pack("<H", (2 + role) | (a << 7) | (b << 6))
    cs[2:4] = pack("<H", link | 0x800)
    cs[4:6] = pack("<H", 0x1100 | (rate << 2) | other)
    cs[12:20] = pack("<HHHH", 0x1234, 0x5678, 0x9abc, 3)
    cs[22:24] = pack("<H", 0x8000 | ((hop & 31) << 8) | (sel << 14) | channel)
    cs[26:28] = pack("<H", 7)
    cs[34:40] = bytes([mapb[0], mapb[1], mapb[2], mapb[3], mapb[4], hop])
    cs[40:42] = pack("<H", 251)
    return bytes(cs)


def _env(link, role, sel, hop, channel, counter, step, pending=0, instant=0, new=(0, 0, 0, 0, 0),
         window=1250, finish_flag=0):
    env = bytearray(156)
    env[4:12] = pack("<II", 0x1000 + link * 0x40, 0x10)
    env[16:20] = pack("<I", 2500)
    env[22] = 5
    env[52:57] = bytes(new)
    env[67] = finish_flag
    env[68:70] = pack("<H", instant)
    env[70] = pending
    env[76:80] = pack("<I", window)
    env[124:130] = pack("<HHH", counter, step, channel)
    env[132:134] = pack("<H", role | 0x10 | ((sel ^ 1) << 9))
    env[141], env[142], env[143] = hop, link, 1
    return bytes(env)


def _case(base, link=0, role=0, rate=0, other=0, sel=0, hop=7, channel=12, a=0, b=1,
          counter=10, step=1, **kw):
    _, mem = base[0]
    arena = bytearray(bytes(mem))
    arena[ENV - ARENA:ENV - ARENA + 156] = _env(link, role, sel, hop, channel, counter, step, **kw)
    cs = EM_CS + 90 * link - ARENA
    arena[cs:cs + 90] = _cs(link, role, rate, other, hop, sel, channel, a, b)
    return (ENV,), case_memory(arena, (), {"plf_slot_188": EM_CS, "w56_pti": (a, b)})


SCENARIOS = [
    dict(),                                                       # master, CSA #1: next channel
    dict(link=1, role=1, rate=1, other=1, a=1, b=0, channel=36, hop=16),
    dict(link=2, role=0, rate=2, other=2, sel=1, a=1, b=1),       # CSA #2: CS+22 untouched
    dict(link=1, role=1, pending=2, instant=11, counter=10,      # channel-map update at its instant
         new=(0x00, 0xff, 0xff, 0xf0, 0x1f)),
    dict(link=0, role=0, rate=1, other=1, pending=3, instant=11,  # PHY update (2M) at its instant
         new=(2, 2, 0, 0, 0)),
    dict(link=2, role=1, rate=3, other=3, window=0x9000, a=0, b=0),  # wide window (>= 0x4000 half-slots)
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
