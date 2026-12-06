# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_ext_adv_data_cmd_handler (llm_adv.o, lib_esp32c3_family).

Model and domain: see _llm_adv_data.py. Set fields (retail llm_adv.o offsets):
+40 u16 active data buffer and +42 its length (`sw a4,40(a5)` stores the pending word
there at +0x180), +44 u16 pending buffer, +46 u16 pending length (`lhu a1,46` at +0x178),
+48 u16 capacity (`lhu a3,48` at +0x114), +52 u16 coex field (`lhu a5,52` at +0x18e),
+64 state (`lbu a3,64` at +0x14e).

r_ip_funcs_p[384] is called with a0=id, a1=entry[46] byte, a2=entry[44] half
(`lhu a2,44; lbu a1,46; mv a0,s4; jalr` at +0x15a..+0x168); btdm_live_args already
records all three. The coexistence hook gets the 12-byte info block at a2
(`addi a2,sp,20` at +0x1fc; stores at sp+20..sp+31), snapshotted.

One branch direction is infeasible: +0x260 `bltu a5(31),a4(len)` is reached only with
(props & 28) == 16, i.e. legacy advertising, and the legacy check at +0x84..+0x90 has
already rejected len > 31 for legacy sets."""
from btdm_app_fixtures import _llm_adv_data as M

EXTRA_COMPARE = M.EXTRA_COMPARE
CALLBACK_EFFECTS = {"ip_slot_1348": M.lookup_effect}
CALLBACK_MEMORY = {"coex_slot_4": ((2, 12),)}

LAYOUT = {"state": 64, "active_buf": 40, "active_len": 42, "pending_buf": 44,
          "pending_len": 46, "capacity": 48, "coex": 52}

# props bits: 1 connectable, 2 scannable, 16 legacy.
SCENARIOS = [
    dict(env215=1),                                   # command state busy -> 12
    dict(id=255),                                     # unknown handle -> 66
    dict(op=5),                                       # bad operation -> 18
    dict(frag=2),                                     # bad fragment preference -> 18
    dict(len=252),                                    # too long -> 18
    dict(props=0x13, op=3, len=31, state=1),          # legacy, complete, 31 bytes
    dict(props=0x13, op=2, len=8),                    # legacy needs op 3 -> 18
    dict(props=0x13, op=3, len=32),                   # legacy over 31 -> 18
    dict(props=0x00, op=4, len=0, state=1),           # unchanged data while configuring -> 18
    dict(props=0x00, op=4, len=0, state=2, active_buf=0),  # no active data -> 18
    dict(props=0x00, op=4, len=3, state=2),           # unchanged data with length -> 18
    dict(props=0x00, op=4, len=0, state=2),           # unchanged data: update(id,0,0)
    dict(props=0x00, op=1, len=0),                    # first fragment empty -> 18
    dict(props=0x02, op=3, len=4),                    # scannable non-legacy -> 18
    dict(props=0x00, op=1, len=4, state=0),           # not configuring, op < 3 -> 12
    dict(props=0x01, op=3, len=4, state=0, lencheck=1),   # connectable, length check fails -> 18
    dict(props=0x01, op=3, len=4, state=0, lencheck=0),   # connectable, length check passes
    dict(props=0x00, op=3, len=40, state=0),          # idle complete data
    dict(props=0x01, op=3, len=4, state=1, lencheck=7),   # second length check -> 69
    dict(props=0x00, op=2, len=10, pending_len=245),  # no space, pending released -> 7
    dict(props=0x00, op=2, len=10, pending_len=245, pending_buf=0),  # no space, nothing pending -> 7
    dict(props=0x00, op=1, len=6),                    # first fragment: release, allocate capacity
    dict(props=0x00, op=1, len=6, pending_buf=0, alloc=0),  # allocation fails -> 7
    dict(props=0x00, op=3, len=0, state=1),           # empty complete: no allocation
    dict(props=0x00, op=3, len=12, alloc=0),          # complete, allocation fails -> 7
    dict(props=0x00, op=0, len=5),                    # intermediate fragment, appended
    dict(props=0x00, op=2, len=5, state=2),           # last fragment while enabled -> 12
    dict(props=0x00, op=3, len=5, state=2),           # complete data while enabled: update
    dict(props=0x10, op=3, len=20, state=0),          # legacy non-connectable while idle
    dict(props=0x00, op=2, len=5, state=1, active_buf=0),  # last fragment, no previous data
    dict(props=0x00, op=2, len=5, state=1, hooks="null"),  # no coex hook table
    dict(props=0x00, op=2, len=5, state=1, hooks="slot_null"),  # hook table without slot 1
    dict(props=0x00, op=3, len=7, state=1, phy1=3, phy2=3, coded=1),  # coded PHYs reported as is
    dict(props=0x00, op=3, len=7, state=1, phy1=3, phy2=3, coded=0),  # coded PHY, 500k off
    dict(props=0x00, op=3, len=7, state=1, phy1=1, phy2=2, interval=0x123456, chmap=5, skip=3),
]


def cases(base):
    yield from M.build(base, LAYOUT, SCENARIOS)
