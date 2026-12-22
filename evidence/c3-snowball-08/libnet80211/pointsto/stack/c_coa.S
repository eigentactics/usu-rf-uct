# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --coa-arity controls (controls-stack.sh): calls through the coexistence adapter table g_coa_funcs_p (the
# coex_rom_osi_funcs_init shape). CASE=1: slot 36 (_malloc_internal) allocates 48 bytes and &g_obj is stored at +16
# of the new block: with --coa-arity --auto-alloc the block is a fresh object and g_obj does not escape; without it
# the call is an unresolved indirect call and g_obj escapes through its result. CASE=2: slot 60 (_timer_setfn) with
# &g_obj as the timer argument: g_obj escapes either way (the adapter keeps it).
        .option nopic
        .section .text.coa_user,"ax",@progbits
        .globl coa_user
        .type coa_user,@function
coa_user:
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        lui a5,%hi(g_coa_funcs_p)
        lw a5,%lo(g_coa_funcs_p)(a5)
        .if CASE == 1
        lw a5,36(a5)
        li a0,48
        jalr a5
        beqz a0,1f
        lui a4,%hi(g_obj)
        addi a4,a4,%lo(g_obj)
        sw a4,16(a0)
        .else
        lw a5,60(a5)
        lui a0,%hi(g_tmr)
        addi a0,a0,%lo(g_tmr)
        lui a1,%hi(coa_user)
        addi a1,a1,%lo(coa_user)
        lui a2,%hi(g_obj)
        addi a2,a2,%lo(g_obj)
        jalr a5
        .endif
1:      li a0,0
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size coa_user, .-coa_user
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
        .section .bss.g_tmr,"aw",@nobits
g_tmr:  .zero 20
