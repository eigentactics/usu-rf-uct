# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_con_start (lld_con.o, libbtdm_app.a, wave56).

(link, params): starts a connection's link-layer driver: allocates and fills the
156-byte connection env, programs the exchange-memory control structure (CS), the
coexistence PTI register 0x6003132c + 4 link and the RX descriptor chain, and
computes the first anchor. params (the start parameters): +0/+2/+4 access address and
CRC words, [6], [7] window size, +8 window offset, +10 interval, +12 latency, +14
timeout, +16..+21 channel-map pairs, [21] hop increment, [22] SCA, +24 initial fine,
+28 clock, +32 anchor, [36] role (0 master, 1 slave), [37] rate, [38] channel
selection #2, [39] alternate timing.
Model (R = 0x427000): the env r_ke_malloc (r_modules_funcs_p[288]) returns at R (or
NULL); lld_con_env (LAYOUT 0x411b00) with the link's slot free; the coexistence
configuration r_modules_funcs_p[416] returns at R+0x100 (or NULL); sdk_cfg_priv_opts
(arena) [26] and [67]; p_lld_env -> R+0x140 ([218] coded PHY); ROM tables
co_sca2ppm, connect_req_dur_tab, rwip_coex_cfg and rwip_priority with the pinned
esp32c3_rev3_rom.elf bytes at their LAYOUT addresses; exchange memory as EM + offset
(r_plf_funcs_p[188], model of f_lld_adv_rep_ind_handler_hack.py).
Callee model: r_modules_funcs_p[480](type, link, &a, &b) stores the two PTI priority
bits through a2/a3 (the C reads them back from the stack; retail likewise), the case's
values.
Observation: the env, lld_con_env, the CS (EM+0x400..) and RX chain (EM+0x1400..)
compared; MMIO writes recorded by the family hook.
Domain: links 0..3 (12 and 32 for the labelled assertion cases), roles 0/1 (2
labelled), rates 0..3, PTI bits 0/1 (2 labelled), clocks near the 28-bit wrap, fines
0..624, configuration fields within and beyond their masks (labelled)."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures import f_lld_adv_rep_ind_handler_hack as A

ARENA = 0x400000
R = 0x427000
ENVB, CFGB, LLDB = R, R + 0x100, R + 0x140
EM = A.EM
LLD_CON_ENV = ARENA + 72448
PRIORITY, COEX_CFG, SCA2PPM, DUR_TAB, LOG = (ARENA + 76544, ARENA + 75776, ARENA + 67840,
                                             ARENA + 68096, ARENA + 70656)
PRIV, P_LLD_ENV = 5724, 5668
PARAMS = 0x2800
ROM = {SCA2PPM: "f401fa00960064004b0032001e001400", DUR_TAB: "6001b400500bee03",
       COEX_CFG: "0003010203000000", PRIORITY: "05010c0110010a010e01100105010a010c010a010a010000"}

EXTRA_COMPARE = ((R, 0x100), (LLD_CON_ENV, 0x30), (EM + 0x400, 0x500), (EM + 0x1400, 0x100))


def _coex(machine, cpu, rv, n, regs):
    model = getattr(machine, "ret_by_cb", None) or {}
    a, b = model.get("w56_pti", (0, 1))
    cpu.mem_write(regs[2], bytes([a]))
    cpu.mem_write(regs[3], bytes([b]))


CALLBACK_EFFECTS = {"mod_slot_480": _coex, "plf_slot_188": A._em_address}


def _case(base, link=1, role=0, rate=0, csa=1, alt=0, fine=100, clock=0x1000, anchor=0x2000,
          sca=3, pti=(0, 1), alloc=True, cfg=(1, 0, 1, 2, 0, 3, 1, 4, 5, 6, 0x10, 0),
          priv26=7, priv67=0, coded=1, log=0, slot_busy=False):
    args, mem = base[0]
    arena = bytearray(mem)
    p = bytearray(0x40)
    p[0:6] = pack("<HHH", 0x1234, 0x5678, 0x9abc)
    p[6], p[7] = 0x5a, 3
    p[8:16] = pack("<HHHH", 10, 0x28, 2, 0x1f4)
    p[16:22] = bytes([0xff, 0xfe, 0xfd, 0xfc, 0x1f, 7])
    p[22] = sca
    p[24:28] = pack("<HH", fine, 0)
    p[28:36] = pack("<II", clock, anchor)
    p[36], p[37], p[38], p[39] = role, rate, csa, alt
    arena[PARAMS:PARAMS + 0x40] = p
    arena[PRIV + 26] = priv26
    arena[PRIV + 67] = priv67
    arena[P_LLD_ENV:P_LLD_ENV + 4] = pack("<I", LLDB)
    lld = bytearray(0x100)
    lld[218] = coded
    slots = bytearray(0x30)
    if slot_busy:
        slots[4 * link:4 * link + 4] = pack("<I", 0x427800) if link < 12 else bytes(4)
    cfgb = bytearray(16)
    if cfg:
        cfgb[0:10] = bytes(cfg[:10])
        cfgb[10:12] = pack("<H", cfg[10])
    overlay = [(R, bytes((0x40 + j) & 0xff for j in range(0x100))), (LLD_CON_ENV, bytes(slots)),
               (CFGB, bytes(cfgb)), (LLDB, bytes(lld)), (LOG, pack("<i", log)),
               (EM + 0x400, bytes(0x500)), (EM + 0x1400, bytes((0x11 * j) & 0xff for j in range(0x100)))]
    overlay += [(addr, bytes.fromhex(v)) for addr, v in ROM.items()]
    model = {"mod_slot_288": ENVB if alloc else 0, "mod_slot_416": CFGB if cfg else 0,
             "ip_slot_612": 0x0abc, "w56_pti": pti}
    return (link, PARAMS + ARENA), case_memory(arena, overlay, model)


SCENARIOS = [
    dict(),                                           # master, 1M
    dict(link=0), dict(link=3),
    dict(slot_busy=True),                             # link already started -> 12
    dict(alloc=False),                                # allocation fails (assert, -> 12)
    dict(role=1),                                     # slave: timed anchor
    dict(role=1, fine=600, rate=2),                   # fine overflow, coded request duration
    dict(role=1, fine=624, rate=3, alt=1),            # alternate timing, coded
    dict(role=1, rate=1, alt=1),                      # alternate timing, 2M
    dict(role=1, rate=0, alt=1, clock=0x0ffffffe),    # 28-bit wrap of the anchor
    dict(rate=1), dict(rate=2, priv67=1), dict(rate=3, priv67=1, coded=0),
    dict(rate=2, priv67=0),                           # coded, no PHY override
    dict(sca=0), dict(sca=7),
    dict(csa=0),                                      # channel selection #1
    dict(pti=(1, 0)), dict(pti=(1, 1)),
    dict(pti=(2, 0)), dict(pti=(0, 2)),               # PTI out of range (assert, labelled)
    dict(cfg=None),                                   # no coexistence configuration
    dict(cfg=(1, 1, 15, 1, 15, 15, 1, 15, 15, 15, 0x1ff, 0)),       # every field at its maximum
    dict(cfg=(2, 16, 16, 2, 0, 0, 2, 16, 16, 16, 0x200, 0)),        # fields beyond masks (labelled)
    dict(log=3),                                      # PTI trace
    dict(log=3, role=1, rate=2, cfg=(1, 2, 3, 0, 4, 5, 1, 6, 7, 8, 0x55, 0)),
    dict(priv26=0), dict(priv26=255),
    dict(role=2),                                     # role out of range (assert, labelled)
    dict(link=12),                                    # link beyond 11 (asserts, labelled)
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
