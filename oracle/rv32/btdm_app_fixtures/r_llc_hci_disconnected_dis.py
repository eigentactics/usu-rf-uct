# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_hci_disconnected_dis (llc_disconnect.o, libbtdm_app.a). Bug C6-5 (coord-6, #1403).

Retail forwards entry registers to r_ip_funcs_p[344] = r_llc_disconnect_end(link_id, status, reason);
the C declared too few parameters, so it matched only while the compiler left the entry
registers untouched (the C4-3 shape, evidence/c6-5/README.md).

   8: lw a5,1376(a5) ; r_ip_funcs_p[344]
   c: jr a5          ; tail call, entry a0..a2 unchanged

The generic and searched cases leave the forwarded registers at the harness's per-case
fill. These cases put in-domain values there (a0 = link id, a1 = status, a2 = disconnect reason): link 1, remote user terminated (0x13); link 2, supervision timeout (0x08).
They reuse the first generic case's memory and add no observation, so the earlier cases'
streams are unchanged; the slot's record already carries the registers the routine reads
(btdm_live_args.json)."""

ARGS = [(1, 0, 19), (2, 0, 8)]


def cases(base):
    for args in ARGS:
        yield args, base[0][1]
