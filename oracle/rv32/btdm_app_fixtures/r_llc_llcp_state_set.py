# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_llcp_state_set (llc.o, libbtdm_app.a, wave55).

(link, selector, state): sets the link's LLCP state in its environment's flags byte
env[68]: selector 0 the local state (bits 0..1), 1 the remote state (bits 2..3, then
r_ip_funcs_p[366](link)), 2 both; it returns early when either is 3.

verifier-audit-02 section-btlld (P3): the flags byte was 0 (or a generic-buffer byte) in
every earlier case, so the other direction's state and the upper bits were never there to
keep. In the firmware the local and remote procedures run independently (r_llc_proc_reg
holds one of each, llc.o +0x3e..+0x6c), so one direction's state is routinely non-zero
while the other is set, and bits 4..7 hold what the heap block held when r_llc_start
allocated it (r_llc_start keeps them, +0x94 `andi a5,a5,-16`). The environment is a
76-byte block (r_llc_start's r_ke_malloc(76)) in the arena, recorded in llc_env[link].
Domain: links 0..2, selector 0..2, state 0..2 (3 is the guarded value), the other
direction's state 1..2, upper nibble any."""
from btdm_app_fixtures import _bitfields as B
import wave55_callbacks as w55

LLC_ENV = B.ARENA + w55.LAYOUT["llc_env"][1]         # 0x411800
ENV = 0x3200                                          # arena offset of the environment

SCENARIOS = (  # link, selector, state, flags
    (0, 0, 1, 0x04),      # local -> 1 while the remote state is 1
    (1, 0, 2, 0x58),      # local -> 2, remote 2, upper bits from the heap
    (0, 1, 1, 0x01),      # remote -> 1 while the local state is 1
    (2, 1, 2, 0xa2),      # remote -> 2, local 2
    (1, 2, 1, 0x30),      # both -> 1, upper bits kept
)


def cases(base):
    for link, selector, state, flags in SCENARIOS:
        env = bytearray(((j * 29 + 0x11) & 0xff) for j in range(76))
        env[68] = flags
        yield B.seeded(base, (link, selector, state), LLC_ENV + 4 * link, B.word(B.ARENA + ENV),
                       arena_writes=((ENV, bytes(env)),))
