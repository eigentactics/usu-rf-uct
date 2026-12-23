# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llm_adv_rep_flow_control_check (llm_scan.o, libbtdm_app.a, wave57).

(): the advertising-report flow-control check. With llm_le_adv_flow_env +2 (the enable
byte) set it calls r_ip_funcs_p[1316/4], and then, when p_llm_env [215] is 1, the enable
byte is still set and the halfword at +0 (the free report count) is 0, it counts a dropped
report in the word at +4 and returns the enable byte; otherwise it returns 0.

bt-cases (2026-12-22): the generic cases read the enable byte as the arena fill (0x42 or
0x4), which no in-domain writer stores (screen (iii): +2 holds 0 or 1). These cases set
it to 1 with p_llm_env pointing at an environment whose [215] is 1 or 0, and the free
count 0 or 3. llm_le_adv_flow_env and p_llm_env sit at their wave57 LAYOUT addresses.
Domain: enable byte 1 (screen (iii)), [215] 0 or 1, free count 0 or 3 (+0 is unconstrained
in screen (iii)), drop counter 7."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
FLOW = ARENA + 75520
P_LLM_ENV = 4660            # arena offset of the pointer word
R = 0x427000

EXTRA_COMPARE = ((FLOW, 8),)

SCENARIOS = ((1, 0), (1, 3), (0, 0))   # (p_llm_env[215], free report count)


def cases(base):
    args, mem = base[0]
    for flag, free in SCENARIOS:
        arena = bytearray(bytes(mem))
        arena[P_LLM_ENV:P_LLM_ENV + 4] = pack("<I", R)
        env = bytearray(256)
        env[215] = flag
        overlay = [(R, bytes(env)), (FLOW, pack("<HBxI", free, 1, 7))]
        yield args, case_memory(arena, overlay)
