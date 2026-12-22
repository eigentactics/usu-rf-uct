# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/o1_joinconst.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.o1_joinconst,"ax",@progbits
    .globl o1_joinconst
o1_joinconst:
    li a5,16
    bnez a1,1f
    li a5,0
1:  sw a5,12(a0)
    ret
