# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
        .option nopic
        .text
        .macro FN name
        .section .text.\name,"ax",@progbits
        .globl \name
\name:
        .endm
FN r_assert          # NN: assert self-loop
        addi sp,sp,-16
        sw ra,12(sp)
        bnez a0, 1f
        call wifi_log
2:      j 2b
1:      call callee
        lw ra,12(sp)
        addi sp,sp,16
        ret
FN r_sclob           # NOT-NN: s0 guarded then zeroed
        addi sp,sp,-16
        sw s0,0(sp)
        mv s0,a0
        beqz s0, 1f
        li s0,0
        mv a0,s0
        call callee
1:      lw s0,0(sp)
        addi sp,sp,16
        ret
FN r_loop            # NOT-NN: guard before loop, reg redefined at loop bottom
        beqz a0, 2f
1:      call callee
        lw a0,0(a1)
        bnez a1, 1b
2:      ret
FN r_tail            # NN: tail
        beqz a0, 1f
        tail callee
1:      ret
FN r_beqzero         # NN semantically (beq a0,zero), guardnn conservative
        beq a0, zero, 1f
        call callee
1:      ret
FN r_weak            # NN by LO12 rule, but weak undefined symbol may be 0
        lui a0,%hi(wsym)
        addi a0,a0,%lo(wsym)
        call callee
        ret
FN r_callthru        # NOT-NN: call through a0 clobbers it
        beqz a0, 1f
        jalr a0
        call callee
1:      ret
FN r_sp              # NN: stack address
        addi a0,sp,8
        call callee
        ret
FN r_next            # NOT-NN: branch to next insn says nothing
        bnez a0, 1f
1:      call callee
        ret
FN r_s_overcall      # NN: s1 guarded, survives call
        addi sp,sp,-16
        sw s1,0(sp)
        sw ra,4(sp)
        mv s1,a0
        beqz s1, 1f
        call other
        mv a0,s1
        call callee
1:      lw s1,0(sp)
        lw ra,4(sp)
        addi sp,sp,16
        ret
FN r_tclob           # NOT-NN: t-reg guarded across call
        mv t2,a0
        beqz t2, 1f
        call other
        mv a0,t2
        call callee
1:      ret
        .weak wsym
