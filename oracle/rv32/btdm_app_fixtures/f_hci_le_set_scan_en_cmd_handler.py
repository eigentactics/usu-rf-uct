# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_scan_en_cmd_handler (llm_scan.o, wave57).

HCI LE Set Scan Enable (legacy): cmd [0] enable, [1] filter duplicates. Model:
_llm_scan.py; llm_cal_duplicate_scan_defer_count is a stub (recorded with its interval
argument). The scan start r_ip_funcs_p[1300] and stop [1084] are stubs whose status
the case chooses. The coex hook's kind is 1 for legacy scanning.
One direction is infeasible: the address-check failure exit tests the status register
at +0x2fa (`beqz s0`), which always holds 18 (set before the range checks) there.
Domain: enable 0..2, filter 0..2, scan states 6..8, own address types 0..3, random
address set or unset (r_modules_funcs_p[0] comparing with co_null_bdaddr), RPA
generation status of r_ip_funcs_p[636], relaxed disable (sdk_cfg_priv_opts+14 bit 2)."""
from btdm_app_fixtures import _llm_scan as M

EXTRA_COMPARE = M.EXTRA_COMPARE
CALLBACK_EFFECTS = M.CALLBACK_EFFECTS
CALL_ARGS = M.CALL_ARGS

SCENARIOS = [
    ([1, 0], dict(env215=2)),                                  # extended HCI in use -> 12
    ([0, 0], dict()),                                          # disable, not scanning -> 12
    ([0, 0], dict(relaxed=4)),                                 # ... relaxed -> 254
    ([0, 0], dict(states=(0, 6, 0, 0), scan_at=1)),            # disable a configured scan -> 12
    ([0, 0], dict(states=(0, 7, 0, 0), scan_at=1)),            # stop
    ([0, 0], dict(states=(0, 7, 0, 0), scan_at=1, rets={"ip_slot_1084": 0x0c})),  # stop refused
    ([0, 0], dict(states=(0, 7, 0, 0), scan_at=1, hooks=False)),
    ([0, 0], dict(states=(0, 7, 0, 0), scan_at=1, hooks="slot_null")),
    ([2, 0], dict()),                                          # bad enable -> 18
    ([1, 2], dict()),                                          # bad filter -> 18
    ([1, 0], dict(states=(1, 2, 3, 1))),                         # no free activity -> 7 (bt-audit)
    ([1, 0], dict(states=(1, 2, 3, 0), param_ptr=None)),       # default parameters allocated
    ([1, 1], dict(states=(1, 2, 3, 0))),                       # start, filter duplicates
    ([1, 0], dict(states=(0, 8, 0, 0), scan_at=1)),            # stopping -> 12
    ([1, 1], dict(states=(0, 7, 0, 0), scan_at=1, dup=0x40)),  # already scanning: filter on
    ([1, 0], dict(states=(0, 7, 0, 0), scan_at=1, dup=0x41)),  # already scanning: filter off
    ([1, 0], dict(states=(0, 6, 0, 0), scan_at=1, own=1)),     # random address set
    ([1, 0], dict(states=(0, 6, 0, 0), scan_at=1, own=1, rets={"mod_slot_0": 1})),  # unset -> 18
    ([1, 0], dict(states=(0, 6, 0, 0), scan_at=1, own=3)),     # RPA, no random fallback needed
    ([1, 0], dict(states=(0, 6, 0, 0), scan_at=1, own=3, rets={"ip_slot_636": 1})),  # RPA pending, random set
    ([1, 0], dict(states=(0, 6, 0, 0), scan_at=1, own=3,
                  rets={"ip_slot_636": 1, "mod_slot_0": [0, 1]})),  # RPA pending, random unset -> 18
    ([1, 0], dict(states=(0, 6, 0, 0), scan_at=1, own=2)),     # RPA with public fallback
    ([1, 0], dict(states=(0, 6, 0, 0), scan_at=1, hooks=False)),
    ([1, 0], dict(states=(0, 6, 0, 0), scan_at=1, hooks="slot_null")),
]


def cases(base):
    for cmd, kw in SCENARIOS:
        yield M.case(base, cmd, **kw)
