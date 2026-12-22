# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# ptsto.py controls, set A (no escapes). Node objects: g_osi_funcs_p slot 372 with a0 = 1008.
        .option nopic
        .macro ALLOC size
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        li a0,\size
        lw a5,372(a5)
        jalr a5
        .endm
        .section .bss.g_tab,"aw",@nobits
        .globl g_tab
g_tab:  .space 8
        .section .bss.g_obj,"aw",@nobits
g_obj:  .space 16
        .section .text.p_direct,"ax",@progbits
        .globl p_direct
        .type p_direct,@function
p_direct:                      # WRITE node+0 (direct)
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC 1008
        sw a1,0(a0)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size p_direct, .-p_direct
        .section .text.p_interior,"ax",@progbits
        .globl p_interior
        .type p_interior,@function
p_interior:                    # WRITE node+0 and node+312 through interior pointers
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC 1008
        addi a5,a0,100
        sw zero,-100(a5)
        sw zero,212(a5)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size p_interior, .-p_interior
        .section .text.p_param_caller,"ax",@progbits
        .globl p_param_caller
        .type p_param_caller,@function
p_param_caller:                # passes a node to p_param_store
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC 1008
        call p_param_store
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size p_param_caller, .-p_param_caller
        .section .text.p_param_store,"ax",@progbits
        .globl p_param_store
        .type p_param_store,@function
p_param_store:                 # WRITE node+0 through a parameter
        sw zero,0(a0)
        ret
        .size p_param_store, .-p_param_store
        .section .text.p_global_put,"ax",@progbits
        .globl p_global_put
        .type p_global_put,@function
p_global_put:                  # publishes a node in g_tab+4
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC 1008
        lui a5,%hi(g_tab+4)
        sw a0,%lo(g_tab+4)(a5)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size p_global_put, .-p_global_put
        .section .text.p_global_get,"ax",@progbits
        .globl p_global_get
        .type p_global_get,@function
p_global_get:                  # WRITE node+0 after loading it from g_tab+4
        lui a5,%hi(g_tab+4)
        lw a5,%lo(g_tab+4)(a5)
        sw zero,0(a5)
        ret
        .size p_global_get, .-p_global_get
        .section .text.p_stack,"ax",@progbits
        .globl p_stack
        .type p_stack,@function
p_stack:                       # WRITE node+0 after a stack spill and reload across a call
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC 1008
        sw a0,4(sp)
        call n_leaf
        lw a5,4(sp)
        sw zero,0(a5)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size p_stack, .-p_stack
        .section .text.p_memset,"ax",@progbits
        .globl p_memset
        .type p_memset,@function
p_memset:                      # ZERO write covering node+0
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC 1008
        li a1,0
        li a2,1008
        call memset
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size p_memset, .-p_memset
        .section .text.n_leaf,"ax",@progbits
        .globl n_leaf
        .type n_leaf,@function
n_leaf: ret
        .size n_leaf, .-n_leaf
        .section .text.n_global,"ax",@progbits
        .globl n_global
        .type n_global,@function
n_global:                      # no WRITE: a global object
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        sw zero,0(a5)
        ret
        .size n_global, .-n_global
        .section .text.n_other,"ax",@progbits
        .globl n_other
        .type n_other,@function
n_other:                       # no WRITE: a 64-byte allocation is not a node
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC 64
        sw zero,0(a0)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size n_other, .-n_other
        .section .text.n_offset,"ax",@progbits
        .globl n_offset
        .type n_offset,@function
n_offset:                      # node+8 only: no WRITE for node+0..3
        addi sp,sp,-16
        sw ra,12(sp)
        ALLOC 1008
        sw zero,8(a0)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size n_offset, .-n_offset
