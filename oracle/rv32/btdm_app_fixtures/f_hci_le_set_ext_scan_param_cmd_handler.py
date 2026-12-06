# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_ext_scan_param_cmd_handler (llm_scan.o, wave57).

HCI LE Set Extended Scan Parameters: (cmd, opcode) returning 1 when the command is
kept as the scan activity's parameters. cmd: [0] own address type, [1] filter policy,
[2] PHY mask, then 6 bytes per PHY at +4: [0] scan type, +2 interval, +4 window.
Model: _llm_scan.py. The previous kept parameters are released at pointer - 12 (the
kernel message header) through r_modules_funcs_p[216].
One direction is infeasible: +0xaa `bgeu a3(3),a1(interval)` follows `interval >= window`
(+0x9a) and `window > 3` (+0xa6), so the interval is never at most 3 there.
Domain: PHY masks 0..7 (1, 4, 5 accepted), intervals and windows 0..0xffff around the
checked bounds, own types and policies 0..4."""
from struct import pack

from btdm_app_fixtures import _llm_scan as M

EXTRA_COMPARE = M.EXTRA_COMPARE
CALLBACK_EFFECTS = M.CALLBACK_EFFECTS


def _cmd(own=0, policy=0, mask=1, phys=((0, 0x60, 0x30), (1, 0x90, 0x48))):
    c = bytearray([own, policy, mask, 0])
    for t, interval, window in phys:
        c += bytes([t, 0]) + pack("<HH", interval, window)
    return c


SCENARIOS = [
    (dict(), dict(env215=1)),                                  # legacy HCI in use -> 12
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, param_ptr="kept")),  # reconfigure, old released
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, param_ptr=None)),    # reconfigure, nothing kept
    (dict(), dict(states=(0, 7, 0, 0), scan_at=1)),            # scanning -> 12
    (dict(), dict(states=(0, 8, 0, 0), scan_at=1)),            # stopping -> 12
    (dict(), dict(states=(1, 2, 3, 0), param_ptr=None)),       # new activity 3
    (dict(), dict(rets={"ip_slot_1196": 9})),                  # no free activity -> 9
    (dict(mask=4), dict(param_ptr=None)),                      # coded only
    (dict(mask=5), dict(param_ptr=None)),                      # 1M + coded
    (dict(mask=2), dict(param_ptr=None)),                      # 2M -> 18
    (dict(mask=0), dict(param_ptr=None)),                      # none -> 18
    (dict(mask=3), dict(param_ptr=None)),                      # 1M + 2M -> 18
    (dict(phys=((0, 0x20, 0x30),)), dict(param_ptr=None)),     # window above interval -> 18
    (dict(phys=((2, 0x60, 0x30),)), dict(param_ptr=None)),     # bad scan type -> 18
    (dict(phys=((0, 0x60, 3),)), dict(param_ptr=None)),        # window below 4 -> 18
    (dict(phys=((1, 4, 4),)), dict(param_ptr=None)),           # minimum interval and window
    (dict(mask=5, phys=((0, 0x60, 0x30), (0, 0x20, 0x30))), dict(param_ptr=None)),  # second PHY bad
    (dict(own=4), dict(param_ptr=None)),                       # bad own type -> 18
    (dict(policy=4), dict(param_ptr=None)),                    # bad policy -> 18
    (dict(own=3, policy=3), dict(param_ptr=None)),             # RPA, extended filter
]


def cases(base):
    for cmd, kw in SCENARIOS:
        yield M.case(base, _cmd(**cmd), **kw)
