# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: f_hci_le_set_ext_scan_rsp_data_cmd_handler (llm_adv.o, lib_esp32c3_family).

Model and domain: see _llm_adv_data.py. Scan-response fields of the 68-byte set
(retail llm_adv.o): +42 u16 coex field, +50 active buffer, +52 active length,
+54 pending buffer, +56 pending length, +58 capacity, +64 state. Operations above 3
are rejected at +0x58 (`li a5,3; bltu a5,a4`), so the later operation-4 test at
+0x31a (`li a3,4; bne a4,a3`) is dead in retail as in the C: one branch direction
there is infeasible. So is the +0xc6 `bltu a2(31),a3(len)` direction that rejects:
it is reached only for (props & 18) == 18, legacy scannable, and the legacy check at
+0x7c..+0x82 already rejected len > 31.

r_ip_funcs_p[476] (update) gets id, pending length, pending buffer; btdm_live_args
records all three. The coexistence hook bt_rf_coex_hooks_p[1](id, 2, &info) gets the
12-byte info block at a2 (`addi a2,sp,20` at +0x20e; stores at sp+20..sp+31)."""
from btdm_app_fixtures import _llm_adv_data as M

EXTRA_COMPARE = M.EXTRA_COMPARE
CALLBACK_EFFECTS = {"ip_slot_1348": M.lookup_effect}
CALLBACK_MEMORY = {"coex_slot_4": ((2, 12),)}

LAYOUT = {"state": 64, "coex": 42, "active_buf": 50, "active_len": 52, "pending_buf": 54,
          "pending_len": 56, "capacity": 58}

# props bits: 1 connectable, 2 scannable, 16 legacy.
SCENARIOS = [
    dict(env215=1),                                   # command state busy -> 12
    dict(id=255),                                     # unknown handle -> 66
    dict(op=4),                                       # operation above 3 -> 18
    dict(frag=2),                                     # bad fragment preference -> 18
    dict(len=252),                                    # too long -> 18
    dict(props=0x12, op=3, len=31),                   # legacy scannable, complete
    dict(props=0x12, op=2, len=8),                    # legacy needs op 3 -> 18
    dict(props=0x12, op=3, len=32),                   # legacy over 31 -> 18
    dict(props=0x02, op=1, len=0),                    # fragment without data -> 18
    dict(props=0x00, op=3, len=4),                    # not scannable, data -> 18
    dict(props=0x00, op=3, len=0),                    # not scannable, empty complete
    dict(props=0x02, op=1, len=4, state=0),           # idle, op != 3 -> 12
    dict(props=0x02, op=3, len=0, state=0),           # idle scannable empty -> 12
    dict(props=0x12, op=3, len=0, state=0),           # idle legacy scannable empty
    dict(props=0x00, op=3, len=0, state=0),           # idle, not scannable, empty
    dict(props=0x12, op=3, len=20, state=0),          # idle legacy scannable data
    dict(props=0x02, op=3, len=40, state=0),          # idle extended scannable data
    dict(props=0x02, op=2, len=10, pending_len=245),  # no space, pending released -> 7
    dict(props=0x02, op=2, len=10, pending_len=245, pending_buf=0),  # no space -> 7
    dict(props=0x02, op=1, len=6),                    # first fragment: release, allocate
    dict(props=0x02, op=1, len=6, pending_buf=0, alloc=0),  # allocation fails -> 7
    dict(props=0x02, op=3, len=12, alloc=0),          # complete, allocation fails -> 7
    dict(props=0x02, op=0, len=5),                    # intermediate fragment, appended
    dict(props=0x02, op=3, len=5, state=2),           # complete while enabled: update
    dict(props=0x02, op=2, len=5, state=1, active_buf=0),  # last fragment, no previous data
    dict(props=0x02, op=2, len=5, state=1),           # last fragment, previous data freed
    dict(props=0x02, op=2, len=5, state=1, hooks="null"),  # no coex hook table
    dict(props=0x02, op=2, len=5, state=1, hooks="slot_null"),  # hook table without slot 1
    dict(props=0x02, op=3, len=7, state=1, phy1=3, phy2=3, coded=1),  # coded PHYs as is
    dict(props=0x02, op=3, len=7, state=1, phy1=3, phy2=3, coded=0),  # coded PHY, 500k off
    dict(props=0x02, op=3, len=7, state=1, phy1=1, phy2=2, interval=0x123456, chmap=5, skip=3),
]


def cases(base):
    yield from M.build(base, LAYOUT, SCENARIOS)
