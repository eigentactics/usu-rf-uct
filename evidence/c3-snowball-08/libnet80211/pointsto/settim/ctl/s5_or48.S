# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/s5_or48.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.s5_or48,"ax",@progbits
    .globl s5_or48
s5_or48:
    lw a4,12(a0)
    lui a6,0
    addi a6,a6,48
    or a4,a4,a6
    sw a4,12(a0)
    ret
