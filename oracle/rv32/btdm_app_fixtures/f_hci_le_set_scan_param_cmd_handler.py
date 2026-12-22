# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_scan_param_cmd_handler (llm_scan.o, wave57).

HCI LE Set Scan Parameters (legacy): cmd [0] scan type, +2 interval, +4 window,
[6] own address type, [7] filter policy. The handler fills the activity's 16-byte
scan parameter block, allocating one through r_modules_funcs_p[200] (size 16) if the
activity has none. Model: _llm_scan.py.
Domain: intervals and windows around 4 and 0x4000, scan types 0..2, own types and
policies 0..4, privacy off (policies 2 and 3 rejected) and on."""
from struct import pack

from btdm_app_fixtures import _llm_scan as M

EXTRA_COMPARE = M.EXTRA_COMPARE
CALLBACK_EFFECTS = M.CALLBACK_EFFECTS


def _cmd(t=1, interval=0x60, window=0x30, own=0, policy=0):
    return bytes([t, 0]) + pack("<HH", interval, window) + bytes([own, policy])


SCENARIOS = [
    (dict(), dict(env215=2)),                                  # extended HCI in use -> 12
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1)),            # reconfigure
    (dict(), dict(states=(0, 7, 0, 0), scan_at=1)),            # scanning -> 12
    (dict(), dict(states=(1, 2, 3, 0), param_ptr=None)),       # new activity, block allocated
    (dict(), dict(states=(1, 2, 3, 0))),                       # new activity with a block
    (dict(), dict(states=(1, 2, 3, 1))),                         # no free activity -> 7 (bt-audit)
    (dict(interval=0x20, window=0x30), dict()),                # window above interval -> 18
    (dict(t=2), dict()),                                       # bad type -> 18
    (dict(interval=4, window=3), dict()),                      # window below 4 -> 18
    (dict(interval=0x4001, window=0x30), dict()),              # interval above 0x4000 -> 18
    (dict(interval=0x4000, window=0x4000), dict()),            # maximum accepted
    (dict(own=4), dict()),                                     # bad own type -> 18
    (dict(policy=4), dict()),                                  # bad policy -> 18
    (dict(policy=2), dict(privacy=0)),                         # extended policy without privacy -> 18
    (dict(policy=3, own=2), dict(privacy=1)),                  # ... with privacy
    (dict(t=0, policy=1, own=1), dict()),                      # passive, filter list, random
]


def cases(base):
    for cmd, kw in SCENARIOS:
        yield M.case(base, _cmd(**cmd), **kw)
