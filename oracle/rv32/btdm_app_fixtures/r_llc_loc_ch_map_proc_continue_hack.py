# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_loc_ch_map_proc_continue_hack (llc_chmap_upd.o, libbtdm_app.a, wave55).

(link, expected_state): local channel-map update procedure. Model (R = 0x427000):
llc_env[link] (LAYOUT 0x411800) -> link env at R (+8 current map, 5 B; +16 latency;
[31] minimum used channels; +66 flags); the procedure (r_ip_funcs_p[1652]) at R+0x100
(+8 new map, +14 instant); the host channel classification r_ip_funcs_p[1260] at
R+0x180; the procedure state r_ip_funcs_p[1664] per call. CALLBACK_EFFECTS models
r_modules_funcs_p[12] (the used-channel count) as the number of set bits among the
37 data channels of the map it is given (a0), as the controller's counter does.
The 5-byte map handed to the update and the PDU sender is snapshotted.
Observation: R..R+0x200 compared.
Domain: maps with 0..37 channels, minimums 2..37, states 0, 1 and 2 (invalid)."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
ENV, PROC, HOST = R, R + 0x100, R + 0x180
LLC_ENV = ARENA + 71680
EXTRA_COMPARE = ((R, 0x200),)
CALLBACK_MEMORY = {"ip_slot_796": ((1, 5),), "llc_llcp_ch_map_update_ind_pdu_send": ((2, 5),)}


def _count(machine, cpu, rv, n, regs):
    data = bytes(cpu.mem_read(regs[0], 5))
    bits = sum(bin(b).count("1") for b in data[:4]) + bin(data[4] & 0x1f).count("1")
    cpu.reg_write(rv.UC_RISCV_REG_A0, bits)


CALLBACK_EFFECTS = {"mod_slot_12": _count}


def _case(base, link=1, expected=0, states=(0, 0), host="ffffffff1f", cur="ffffffff1f", minimum=2,
          apply=0):
    args, mem = base[0]
    env = bytearray(((j * 7 + 2) & 0xff) for j in range(0x80))
    env[8:13] = bytes.fromhex(cur)
    env[16:18] = pack("<H", 3)
    env[31] = minimum
    env[66:68] = pack("<H", 0x0110)
    proc = bytearray(((j * 3 + 5) & 0xff) for j in range(0x40))
    overlay = [(LLC_ENV + 4 * link, pack("<I", ENV)), (ENV, bytes(env)), (PROC, bytes(proc)),
               (HOST, bytes.fromhex(host) + bytes(3))]
    model = {"ip_slot_1652": PROC, "ip_slot_1664": list(states), "ip_slot_1260": HOST,
             "ip_slot_824": 0x0100, "ip_slot_796": apply}
    return (link, expected), case_memory(mem, overlay, model)


SCENARIOS = [
    dict(expected=1, states=(0,)),                    # not in the expected state
    dict(),                                           # same map: nothing to do
    dict(host="ff00ffff1f"),                          # new map: update sent
    dict(host="ff00ffff1f", apply=1),                 # update refused by the link layer
    dict(host="0100000000", minimum=3),               # too few channels: filled up to 3
    dict(host="0000000000", minimum=37),              # none: every channel added
    dict(host="0100000000", minimum=2, cur="0300000000"),   # filled map equals current
    dict(expected=1, states=(1, 1)),                  # instant passed: map applied
    dict(expected=2, states=(2, 2, 2)),               # invalid state: reported
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
