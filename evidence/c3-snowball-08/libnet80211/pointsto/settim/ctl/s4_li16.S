# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/s4_li16.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.s4_li16,"ax",@progbits
    .globl s4_li16
s4_li16:
    li a5,16
    sw a5,12(a0)
    ret
