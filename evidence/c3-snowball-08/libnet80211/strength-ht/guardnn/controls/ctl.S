# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# guardnn.py controls. Each function calls `callee` at the address its expected.txt line names.
        .option nopic
        .text
        .section .text.p_guard,"ax",@progbits
        .globl p_guard
p_guard:                       # NN: beqz a0 -> ret; fall-through calls with a0
        beqz a0, 1f
        call callee
1:      ret
        .section .text.p_bnez,"ax",@progbits
        .globl p_bnez
p_bnez:                        # NN: bnez a0 -> call
        bnez a0, 1f
        ret
1:      call callee
        ret
        .section .text.p_sreg,"ax",@progbits
        .globl p_sreg
p_sreg:                        # NN: guard in s0, survives an intervening call, mv a0,s0
        addi sp,sp,-16
        sw s0,0(sp)
        sw ra,4(sp)
        mv s0,a0
        beqz s0, 1f
        call other
        mv a0,s0
        call callee
1:      lw s0,0(sp)
        lw ra,4(sp)
        addi sp,sp,16
        ret
        .section .text.n_nullarm,"ax",@progbits
        .globl n_nullarm
n_nullarm:                     # NOT-NN: the NULL arm reaches the call
        bnez a0, 1f
        call callee
1:      ret
        .section .text.n_clobber,"ax",@progbits
        .globl n_clobber
n_clobber:                     # NOT-NN: a0 reloaded after the guard
        beqz a0, 1f
        lw a0,0(a0)
        call callee
1:      ret
        .section .text.n_callclob,"ax",@progbits
        .globl n_callclob
n_callclob:                    # NOT-NN: an intervening call clobbers a0
        beqz a0, 1f
        call other
        call callee
1:      ret
        .section .text.n_otherreg,"ax",@progbits
        .globl n_otherreg
n_otherreg:                    # NOT-NN: guard tests a1, call passes a0
        beqz a1, 1f
        call callee
1:      ret
        .section .text.n_join,"ax",@progbits
        .globl n_join
n_join:                        # NOT-NN: one path guarded, the other joins unguarded
        beqz a1, 2f
        beqz a0, 1f
2:      call callee
1:      ret
        .section .text.n_big,"ax",@progbits
        .globl n_big
n_big:                         # NOT-NN: guarded value + 2048 (outside the constant rule)
        beqz a0, 1f
        li t0, 2048
        add a0,a0,t0
        call callee
1:      ret
        .section .text.p_plus,"ax",@progbits
        .globl p_plus
p_plus:                        # NN: guarded value + 12
        beqz a0, 1f
        addi a0,a0,12
        call callee
1:      ret
