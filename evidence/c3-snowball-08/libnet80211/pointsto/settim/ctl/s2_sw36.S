# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/s2_sw36.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.s2_sw36,"ax",@progbits
    .globl s2_sw36
s2_sw36:
    sw a2,36(a0)
    ret
