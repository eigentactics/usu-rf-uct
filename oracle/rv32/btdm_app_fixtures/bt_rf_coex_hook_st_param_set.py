# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: bt_rf_coex_hook_st_param_set (rf_coexist_hook.o, libbtdm_app.a, wave57).

(context, state, param): decides whether a coexistence state lets Wi-Fi sleep, stores
the decision at coex_hook_wifi_sleep_flag[2 state + 1], logs it, and passes
coex_hook_check_wifi_sleep() to r_osi_funcs_p[43] (+0xc6..+0x220).
States 1..7 dispatch through the switch table in .rodata.bt_rf_coex_hook_st_param_set
(+0x22..+0x32): 1, 3, 5, 6 set the flag; 2 (extended advertising: [8] channel bits,
[9] the CSWTCH.25 overhead index, [10] PHY, [11] repetitions, +4 length, +0 interval),
4 (+0 interval, +4 length, [6] PHY) and 7 (connection: +0 interval, +2 latency, +4
window, [6] role; logs "CHK: ACT ...") compare a duration from
coex_hook_calc_aux_adv_dur against 6000/50000 us and the interval; other states
clear it.
Before this fixture retail faulted for states 3..8: wave57's linker script placed the
member's .rodata (the switch table and the format strings) after the LAYOUT-placed
CSWTCH.25, inside the arena every case overwrites, so `jr a5` (+0x32) jumped through
case bytes. verify.py now places .rodata right after .text (btapp-left).
Model: param block at arena 0x2800; CSWTCH.25 (LAYOUT, arena 0x1a74) holds the pinned
member bytes 88 00 00 00 90 04 3e 02 (int16 136, 0, 1168, 574); g_bt_plf_log_level
(LAYOUT) per case; coex_hook_calc_aux_adv_dur and coex_hook_check_wifi_sleep answer
per case. Observation: the arena (the flag table at 0x1828 included), the calls and
the console lines.
Domain: states 0..9, PHY and index bytes 0..3 (index 4..5 labelled: retail adds no
overhead), durations around both limits."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
PARAMS = 0x2800
CSWTCH = 6772
LOG = ARENA + 68096
TABLE = bytes.fromhex("8800000090043e02")


def _case(base, state, p=b"", dur=0, sleep=0, log=0, ctx=5):
    args, mem = base[0]
    arena = bytearray(mem)
    arena[CSWTCH:CSWTCH + 8] = TABLE
    block = bytearray(16)
    block[:len(p)] = p
    arena[PARAMS:PARAMS + 16] = block
    model = {"coex_hook_calc_aux_adv_dur": dur, "coex_hook_check_wifi_sleep": sleep}
    return (ctx, state, ARENA + PARAMS), case_memory(arena, [(LOG, pack("<i", log))], model)


def _adv(interval, length, bits, index, phy, reps):
    return pack("<IH", interval, length) + bytes([0, 0, bits, index, phy, reps])


def _con(interval, latency, window, role):
    return pack("<HHH", interval, latency, window) + bytes([role])


SCENARIOS = [
    dict(state=0), dict(state=8), dict(state=9),
    dict(state=1), dict(state=3), dict(state=5), dict(state=6, sleep=1),
    dict(state=1, log=3), dict(state=1, log=3, sleep=1),           # "SLP2" / "UNSLP2"
    # state 2: > 50000 us; (6000, 50000] against (reps + 1) interval 625 / 10; <= 6000
    dict(state=2, p=_adv(100, 200, 0x07, 1, 1, 0), dur=60000),
    dict(state=2, p=_adv(100, 200, 0x07, 0, 1, 0), dur=7000),
    dict(state=2, p=_adv(2, 200, 0x05, 2, 2, 1), dur=7000),
    dict(state=2, p=_adv(2, 200, 0x00, 3, 2, 3), dur=20000),
    dict(state=2, p=_adv(100, 200, 0x01, 4, 1, 0), dur=7000),      # index 4 (labelled)
    dict(state=2, p=_adv(100, 200, 0x07, 1, 1, 0), dur=1000),
    dict(state=2, p=_adv(1, 20, 0x07, 3, 3, 0), dur=5000),          # 5000 + overhead > 6000
    # state 4
    dict(state=4, p=_con(0, 0, 0, 0)[:0] + pack("<IHB", 100, 300, 1), dur=60000),
    dict(state=4, p=pack("<IHB", 1, 300, 2), dur=7000),
    dict(state=4, p=pack("<IHB", 100, 300, 2), dur=7000),
    dict(state=4, p=pack("<IHB", 100, 30, 3), dur=3000),
    # state 7: role 0 (latency counts), role 1; window above 50000 us, above / below 6000 us
    dict(state=7, p=_con(80, 2, 100, 0)),
    dict(state=7, p=_con(80, 0, 4, 0)),
    dict(state=7, p=_con(8, 0, 4, 1)),
    dict(state=7, p=_con(800, 3, 20, 1)),
    dict(state=7, p=_con(16, 1, 20, 0)),
    dict(state=7, p=_con(80, 2, 20, 0), log=3, ctx=9),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
