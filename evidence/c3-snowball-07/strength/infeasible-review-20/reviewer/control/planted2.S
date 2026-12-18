# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
    .section .text.pm_coex_recalculate_wifi_time_slice,"ax",@progbits
local_body:
    nop
    .section .data.slot2,"aw",@progbits
    .word local_body+0x36
