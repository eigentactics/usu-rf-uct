# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Observation fixture: hci_acl_data_handler (llc_hci.o, libbtdm_app.a, wave55).

(msgid, msg, dest): queues an HCI ACL data packet on the link's TX descriptor. The
generic cases' descriptor (r_ip_funcs_p[200]) is a word of the ENV_BUF block the family
fills (ENV_BUF + 0x800 + 0x100 k), where the body stores the descriptor's header word
(+6); no case compared it. EXTRA_COMPARE adds that block (found by the
C3_BTDM_COMPARE_ENV survey). No hand cases: the stored cases already reach the store,
including the over-long length that retail reports (line 545) and keeps."""

EXTRA_COMPARE = ((0x425800, 0x400),)
