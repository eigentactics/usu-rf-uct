# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: vnd_hci_command_handler_wrapper (vshci_task.o, libbtdm_app.a). Bug C6-5 (coord-6, #1403).

A kernel message handler (msgid, param, dest_id, src_id). Retail tail-calls
r_modules_funcs_p[157] = r_vnd_hci_command_handler with entry a0..a3 unchanged:

   8: lw a5,628(a5)
   c: jr a5

The routine reads a1, a3 (btdm_live_args.json). The C declared the wrapper and the slot as
(void), so it matched only while the compiler left the entry registers untouched (the C4-3
shape, evidence/c6-5/README.md).

The generic cases leave a0..a3 at the harness's per-case fill. These cases pass in-domain
values: an HCI command message id, a parameter pointer into the argument buffers, and
small task ids (dest, src). They reuse the first generic case's memory and add no
observation, so the earlier cases' streams are unchanged."""

ARGS = [(0x0801, 0x402800, 0x0001, 0x0003), (0x0802, 0x402980, 0x0002, 0x0006)]


def cases(base):
    for args in ARGS:
        yield args, base[0][1]
