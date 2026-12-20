# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# callers.py control (review 52 C2): t_mid's mid-body label is referenced from .data; t_clean is only
# called. Expected: callers.py t_mid -> a MID line and exit 1; callers.py t_clean -> CALL ... NN, exit 0.
        .option nopic
        .section .text.t_mid,"ax",@progbits
        .globl t_mid
t_mid:  beqz a0, 1f
        nop
.Lmid:  ret
1:      ret
        .section .text.t_clean,"ax",@progbits
        .globl t_clean
t_clean: ret
        .section .text.user,"ax",@progbits
        .globl user
user:   addi sp,sp,-16
        sw ra,12(sp)
        beqz a0, 2f
        call t_mid
2:      lw ra,12(sp)
        addi sp,sp,16
        ret
        .section .text.user2,"ax",@progbits
        .globl user2
user2:  bnez a0, 3f
        ret
3:      tail t_clean
        .section .data.tab,"aw",@progbits
        .word .Lmid
