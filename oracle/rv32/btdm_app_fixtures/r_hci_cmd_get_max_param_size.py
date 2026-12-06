# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_hci_cmd_get_max_param_size (hci_tl.o, libbtdm_app.a). Bug C6-5 (coord-6, #1403).

Retail forwards entry registers to r_ip_funcs_p[36] = r_hci_look_for_cmd_desc(opcode);
the C declared too few parameters, so it matched only while the compiler left the entry
registers untouched (the C4-3 shape, evidence/c6-5/README.md).

   c: lw a5,144(a5)  ; r_ip_funcs_p[36]
  10: jalr a5          ; a0 = entry a0 (opcode), unchanged

The generic and searched cases leave the forwarded registers at the harness's per-case
fill. These cases put in-domain values there (a0 = HCI opcode): LE Set Advertising Data (0x2008) and Reset (0x0c03).
They reuse the first generic case's memory and add no observation, so the earlier cases'
streams are unchanged; the slot's record already carries the registers the routine reads
(btdm_live_args.json)."""

ARGS = [(8200,), (3075,)]


def cases(base):
    for args in ARGS:
        yield args, base[0][1]
