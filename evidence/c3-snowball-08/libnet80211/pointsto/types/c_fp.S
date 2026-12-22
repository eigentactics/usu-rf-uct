# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-types controls for --exact-ret, --fnptr, --entry-refs and --auto-alloc (types/controls-types.sh).
# Allocation: f_mk returns a fresh node (slot 372, size 1008). Every function here is global, so without
# --entry-refs each one is an external entry point whose parameters are X | ESC.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .macro FN name
        .section .text.\name,"ax",@progbits
        .globl \name
        .type \name,@function
\name:
        .endm

FN f_mk                         # returns a node or NULL
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_mk, .-f_mk

FN f_exact                      # --exact-ret: the call returns only the node, so this store is no escape
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        call f_mk
        mv s0,a0
        beqz a0,1f
        call f_mk
        sw a0,8(s0)             # node into node+8 (tracked); without --exact-ret s0 also holds X
1:      lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_exact, .-f_exact

FN f_table_call                 # --fnptr: f_cb is the only function in the table, so the call binds only it
        addi sp,sp,-16
        sw ra,12(sp)
        call f_mk
        lui a5,%hi(f_table)
        lw a5,%lo(f_table)(a5)
        jalr a5
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_table_call, .-f_table_call

        .section .text.f_cb,"ax",@progbits
        .type f_cb,@function
f_cb:                           # WRITE node+0 (a0 is the node from f_table_call)
        sw zero,0(a0)
        ret
        .size f_cb, .-f_cb

FN f_unresolved                 # --fnptr: a target loaded from a parameter (untracked): the node escapes
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        mv s0,a0
        call f_mk
        lw a5,0(s0)
        jalr a5
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_unresolved, .-f_unresolved

FN f_register                   # --fnptr: f_cb2's address goes to an external, so outside code may call it
        lui a0,%hi(f_cb2)
        addi a0,a0,%lo(f_cb2)
        tail ext_register
        .size f_register, .-f_register

        .section .text.f_cb2,"ax",@progbits
        .type f_cb2,@function
f_cb2:                          # with its address escaped, a0 is X | ESC: storing g_keep's node through it escapes
        lui a5,%hi(g_keep)
        lw a5,%lo(g_keep)(a5)
        sw a5,0(a0)
        ret
        .size f_cb2, .-f_cb2

FN f_keep                       # g_keep holds a node
        addi sp,sp,-16
        sw ra,12(sp)
        call f_mk
        lui a5,%hi(g_keep)
        sw a0,%lo(g_keep)(a5)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_keep, .-f_keep

FN f_ret                        # returns g_keep's node: an escape only if f_ret is entered from outside
        lui a5,%hi(g_keep)
        lw a0,%lo(g_keep)(a5)
        ret
        .size f_ret, .-f_ret

FN f_heap                       # --auto-alloc: a container from slot 360 (no --alloc) holds a node
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        li a0,64
        OSI 360
        mv s0,a0
        beqz a0,1f
        call f_mk
        sw a0,4(s0)             # without --auto-alloc s0 is X: the node escapes here
1:      lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_heap, .-f_heap

FN f_zcall                      # --zero-init: the zeroed container's +8 was never stored, so it is NULL: no call
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        li a0,64
        OSI 372
        mv s0,a0
        beqz a0,1f
        call f_mk
        lw a5,8(s0)
        jalr a5                 # without --zero-init the target is X: the node (a0) escapes here
1:      lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_zcall, .-f_zcall

FN f_zblock                     # --zero-init negative: a block copy of unknown bytes into the container first
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        sw s1,4(sp)
        mv s1,a0
        li a0,48
        OSI 372
        mv s0,a0
        beqz a0,1f
        mv a1,s1
        li a2,16
        call memcpy
        call f_mk
        lw a5,8(s0)
        jalr a5                 # the copied word may be any pointer: unresolved, the node escapes
1:      lw s1,4(sp)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_zblock, .-f_zblock

FN f_extcall                    # --fnptr: the table holds an external's address: a direct call to ext_sink2
        addi sp,sp,-16
        sw ra,12(sp)
        call f_mk
        lui a5,%hi(f_table2)
        lw a5,%lo(f_table2)(a5)
        jalr a5
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f_extcall, .-f_extcall

        .section .data.f_table2,"aw"
        .p2align 2
        .type f_table2,@object
f_table2:
        .word ext_sink2
        .size f_table2, 4
        .section .text.f_cb3,"ax",@progbits
        .type f_cb3,@function
f_cb3:                          # address taken (f_table3) but never escaped: with --fnptr no unknown call reaches it
        sw zero,0(a0)
        ret
        .size f_cb3, .-f_cb3

        .section .data.f_table3,"aw"
        .p2align 2
        .type f_table3,@object
f_table3:
        .word f_cb3
        .size f_table3, 4
        .section .data.f_table,"aw"
        .p2align 2
        .type f_table,@object
f_table:
        .word f_cb
        .size f_table, 4
        .section .bss.g_keep,"aw",@nobits
        .p2align 2
        .globl g_keep
        .type g_keep,@object
g_keep:
        .zero 4
        .size g_keep, 4
