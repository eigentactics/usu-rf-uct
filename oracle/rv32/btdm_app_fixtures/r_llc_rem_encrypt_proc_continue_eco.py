# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_rem_encrypt_proc_continue_eco (llc_encrypt.o, lib_esp32c3_family, wave54).

(link, expected_state, status): the ECO wrapper of the remote encryption procedure. In
state 16 (START_ENC_RSP received) it finishes the procedure itself; otherwise it clears
the link's bit in the pending mask (wrong state, or state 18) and continues with the ROM
r_llc_rem_encrypt_proc_continue (a stub here, recorded).
Model (R = 0x427000): llc_env[link] (LAYOUT 0x411400) -> link env at R (+66 flags, [68]
procedure flags); the procedure (r_ip_funcs_p[1652]) at R+0x100 ([58] notify flag);
the pending-mask word r_ip_funcs_p[2320] returns at R+0x180; the link-count
configuration r_plf_funcs_p[56] at R+0x1c0; the state r_ip_funcs_p[1664] per call.
Observation: R..R+0x200 compared.
Domain: links 0..3 and 4 (beyond the count), states 16, 18 and others, status 0 or an
error, notify flag 0/1, procedure flags with both low bits set or not."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
ENV, PROC, MASK, CFG = R, R + 0x100, R + 0x180, R + 0x1c0
LLC_ENV = ARENA + 70656
EXTRA_COMPARE = ((R, 0x200),)


def _case(base, link=1, expected=16, states=(16, 16), status=0, notify=0, pflags=0, env=True):
    args, mem = base[0]
    e = bytearray(((j * 7 + 2) & 0xff) for j in range(0x80))
    e[66:68] = pack("<H", 0x0221)
    e[68] = pflags
    proc = bytearray(((j * 3 + 5) & 0xff) for j in range(0x40))
    proc[58] = notify
    cfg = bytearray(32)
    cfg[13] = 4
    overlay = [(LLC_ENV + 4 * link, pack("<I", ENV if env else 0)), (ENV, bytes(e)), (PROC, bytes(proc)),
               (MASK, pack("<H", 0xffff)), (CFG, bytes(cfg))]
    model = {"ip_slot_1652": PROC, "ip_slot_2320": MASK, "ip_slot_1664": list(states), "plf_slot_56": CFG}
    return (link, expected, status), case_memory(mem, overlay, model)


SCENARIOS = [
    dict(expected=16, states=(15,)),                  # wrong state: mask cleared, ROM path
    dict(expected=18, states=(18, 18)),               # state 18: mask cleared, ROM path
    dict(expected=17, states=(17, 17)),               # other state: ROM path only
    dict(),                                           # finished, encryption on
    dict(status=0x06),                                # finished with an error, no notify
    dict(status=0x06, notify=1),                      # ... notify requested
    dict(notify=1),
    dict(pflags=3),                                   # procedures busy: no completion
    dict(link=4, states=(16, 16)),                    # beyond the link count
    dict(link=3),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
