# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/o3_joinaddi.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.o3_joinaddi,"ax",@progbits
    .globl o3_joinaddi
o3_joinaddi:
    addi a3,a0,38
    bnez a1,1f
    addi a3,a0,30
1:  sh a1,0(a3)
    ret
