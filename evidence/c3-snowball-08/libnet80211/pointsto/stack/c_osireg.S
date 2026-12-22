# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# osi_arity.py fix control (controls-osiarity.sh): reg passes &g_obj as the callback argument (a1) of the OS adapter
# slot 456. With the fixed table (_coex_schm_register_cb, 2 arguments, retained) g_obj escapes; with the old parse
# (slot named cb, 1 argument) it did not.
        .option nopic
        .section .text.reg,"ax",@progbits
        .globl reg
        .type reg,@function
reg:
        addi sp,sp,-16
        sw ra,12(sp)
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,456(a5)
        li a0,0
        lui a1,%hi(g_obj)
        addi a1,a1,%lo(g_obj)
        jalr a5
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size reg, .-reg
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
