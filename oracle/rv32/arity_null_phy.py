# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""NULL pointer arguments of the phy lane of arity-crossarchive-01 (see arity_null_args.py).

Lane: libphy (wave43, wave44), libcoexist (wave45), libbtbb (wave46), libwapi (wave47) and
libespnow (wave48). Evidence: evidence/arity-crossarchive-01/phy/.

Bodies left out on purpose:
- bt_bb_set_max_gain a0 and mt_set_lmk a2: retail tests them against zero, but they are a mode
  and a flag (integers), not pointers.
- esp_now_remain_on_channel a0: wave48's generic loop already passes NULL in case 0.
"""

NULL_ARGS = {
    # libcoexist: bnez a0 at +0xe before the first lw 0(a0); NULL prints and returns 258.
    'esp_coex_adapter_register': (0,),
}
NULL_CASES_BY_BODY = {}
PTR_FILL = frozenset()
