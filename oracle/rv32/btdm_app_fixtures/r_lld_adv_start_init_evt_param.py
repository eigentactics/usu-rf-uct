# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""r_lld_adv_start_init_evt_param: compare the ets_printf format text (string-audit-claude).

The wave stubs record ets_printf by name only, so the C's placeholder "" format passed
every case that reaches the PTI log. Retail (lld_adv.o) passes .LC5
"TX PTI [LDC] [EN%d] [%d] \\n" (+0x394, advertising descriptor) and .LC3
"TX PTI [LDC ADV] [EN%d] [%d] \\n" (+0x698, scan-response descriptor). The snapshot is
27 bytes from a0: all of .LC5 with its NUL, and a prefix of .LC3 that tells both apart
("TX PTI [LDC] " vs "TX PTI [LDC "), so it never reads past either retail literal."""

CALLBACK_MEMORY = {"ets_printf": 27}
