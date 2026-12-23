# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Reviewer's controls (infeasible-review 94, 2026-12-22)
        .option norelax
        .section .text.pc_neg,"ax",@progbits
        .globl pc_neg
pc_neg:                 # entered with a0 = -1: a5 = 0 + (-1) = -1, so beq is always taken
        li a5,0
        addi a5,a5,-1
        beq a5,a0,1f
        ret
1:      ret
        .section .text.pc_neg2,"ax",@progbits
        .globl pc_neg2
pc_neg2:                # a0 = 0x7ff: li a5,-1 then compare a5 with (a0 + -0x800) = -1 -> always taken
        li a5,-1
        addi a4,a0,-2048
        beq a5,a4,1f
        ret
1:      ret
