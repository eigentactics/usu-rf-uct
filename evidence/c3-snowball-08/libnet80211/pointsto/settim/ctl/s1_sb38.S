# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/s1_sb38.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.s1_sb38,"ax",@progbits
    .globl s1_sb38
s1_sb38:
    sb a1,38(a0)
    ret
