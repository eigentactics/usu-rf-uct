# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""rw_le_v9_testmode_tx_init: PRBS9 as prbs9_gen leaves it (bttestmode2).  The body calls prbs9_gen(PRBS9) and
copies the 1028-byte pattern word by word into the exchange memory's TX buffer at
0x3fcd0340.  The fixture's prbs9_gen stub writes nothing, so the copy moved zeros onto
zeros and a wrong index, shift or byte order in it was unseen (strict survey of 702cc0c5).
These cases replay the first base cases with PRBS9 holding the real pattern, which is the
only thing prbs9_gen can leave there."""
from bttm_cases import PRBS9_ADDR, prbs9_bytes, with_writes


def cases(base):
    pattern = prbs9_bytes()
    for args, memory in base[:4]:
        yield args, with_writes(memory, [], getattr(memory, "ret_by_cb", None),
                                [*getattr(memory, "overlay", ()), (PRBS9_ADDR, pattern)])
