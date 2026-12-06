# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_ext_scan_en_cmd_handler (llm_scan.o, wave57).

HCI LE Set Extended Scan Enable: cmd [0] enable, [1] filter duplicates (0..2, 2 =
reset each period), +2 u16 duration, +4 u16 period. Model: _llm_scan.py. The update
of a running scan calls r_ip_funcs_p[1028](duration, period, random address or NULL);
a refused stop restores the configured state and calls r_modules_funcs_p[184](3, 0)
and r_ip_funcs_p[1340]. The coex hook's kind is 3 for extended scanning.
One direction is outside the domain: +0x1b8 is the NULL test of a scanning activity's
parameter pointer; retail asserts (line 681) and then dereferences the NULL pointer,
which faults. A scanning activity always holds its parameters.
Domain: enable 0..2, filter 0..3, durations and periods 0..0xffff around the
duration < period * 128 bound, scan states 6..8, own address types 0..3, relaxed
disable (sdk_cfg_priv_opts+14 bit 3)."""
from struct import pack

from btdm_app_fixtures import _llm_scan as M

EXTRA_COMPARE = M.EXTRA_COMPARE
CALLBACK_EFFECTS = M.CALLBACK_EFFECTS
CALL_ARGS = M.CALL_ARGS


def _cmd(en=1, filt=0, duration=0, period=0):
    return bytes([en, filt]) + pack("<HH", duration, period)


SCENARIOS = [
    (dict(), dict(env215=1)),                                  # legacy HCI in use -> 12
    (dict(en=0), dict()),                                      # disable, not scanning -> 12
    (dict(en=0), dict(relaxed=8)),                             # ... relaxed -> 254
    (dict(en=0), dict(states=(0, 7, 0, 0), scan_at=1)),        # stop
    (dict(en=0), dict(states=(0, 7, 0, 0), scan_at=1, rets={"ip_slot_1084": 0x0c})),  # refused
    (dict(en=0), dict(states=(0, 7, 0, 0), scan_at=1, hooks=False)),
    (dict(en=0), dict(states=(0, 6, 0, 0), scan_at=1)),        # configured, not scanning -> 12
    (dict(en=2), dict()),                                      # bad enable -> 18
    (dict(filt=3), dict()),                                    # bad filter -> 18
    (dict(filt=2, duration=10, period=0), dict()),             # periodic reset needs a period -> 18
    (dict(filt=2, duration=0, period=1), dict()),              # ... and a duration -> 18
    (dict(filt=2, duration=127, period=1), dict(states=(0, 6, 0, 0), scan_at=1)),  # accepted
    (dict(duration=128, period=1), dict()),                    # duration not below period*128 -> 18
    (dict(duration=500, period=0), dict(states=(0, 6, 0, 0), scan_at=1)),  # duration only
    (dict(), dict(states=(0, 8, 0, 0), scan_at=1)),            # stopping -> 12
    (dict(filt=1, duration=5, period=2), dict(states=(0, 7, 0, 0), scan_at=1)),  # update, public
    (dict(filt=0), dict(states=(0, 7, 0, 0), scan_at=1, own=2)),   # update, random address
    (dict(), dict(rets={"ip_slot_1196": 9})),                  # no free activity -> 9
    (dict(filt=1), dict(states=(1, 2, 3, 0), param_ptr=None)), # new scan, default parameters
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, own=1)),     # random address set
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, own=1, rets={"mod_slot_0": 1})),  # unset -> 18
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, own=3, rets={"ip_slot_636": 1})),  # RPA pending
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, own=3,
                  rets={"ip_slot_636": 1, "mod_slot_0": 1})),  # RPA pending, random unset -> 18
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, own=3)),     # RPA ready
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, hooks="slot_null")),
    (dict(en=0), dict(states=(0, 7, 0, 0), scan_at=1, hooks="slot_null")),  # stop, hooks[0] NULL
    (dict(), dict(states=(0, 6, 0, 0), scan_at=1, hooks=False)),            # start, no hook table
]


def cases(base):
    for cmd, kw in SCENARIOS:
        yield M.case(base, _cmd(**cmd), **kw)
