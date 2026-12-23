# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --queue-items controls for review 100's surviving mutants (controls-retm.sh; queue_more.json lists both sends).
#   CASE=1: qcall4 passes its frame (holding &g_m) to qpost4, which spills that pointer at sp+20 and sends an item at an
#           unknown own-frame offset (sp+8 + (g_lvl & 4)): the stack summary must leak qpost4's frame, so the spilled
#           pointer is kept and g_m escapes from qcall4's frame;
#   CASE=3: qcall6 passes its frame (holding &g_m) to qpost6, which spills that pointer at sp+20 and puts its own frame
#           address sp+24 into the item word sp+12: the stack summary must leak qpost6's frame (review 100), so g_m escapes;
#   CASE=2: qpost5 stores &g_obj in the woken-flag slot sp+4 before the send (out argument), then reloads the slot and
#           hands it to an external: the adapter's write is conditional (a weak update), so g_obj escapes.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
.if CASE == 1
        .section .text.qpost4,"ax",@progbits
        .type qpost4,@function
qpost4:
        addi sp,sp,-48
        sw ra,44(sp)
        sw a1,20(sp)
        sw a0,8(sp)
        sw zero,4(sp)
        lui t1,%hi(g_lvl)
        lw t1,%lo(g_lvl)(t1)
        andi t1,t1,4
        add t1,t1,sp
        lui a4,%hi(g_q)
        lw a0,%lo(g_q)(a4)
        addi a2,sp,4
        addi a1,t1,8
        OSI 104
        lw ra,44(sp)
        addi sp,sp,48
        ret
        .size qpost4, .-qpost4
        .section .text.qcall4,"ax",@progbits
        .globl qcall4
        .type qcall4,@function
qcall4:
        addi sp,sp,-32
        sw ra,28(sp)
        lui a5,%hi(g_m)
        addi a5,a5,%lo(g_m)
        sw a5,8(sp)
        li a0,32
        addi a1,sp,8
        call qpost4
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size qcall4, .-qcall4
.elseif CASE == 3
        .section .text.qpost6,"ax",@progbits
        .type qpost6,@function
qpost6:
        addi sp,sp,-48
        sw ra,44(sp)
        sw a1,20(sp)
        sw a0,8(sp)
        addi a5,sp,24
        sw a5,12(sp)
        sw zero,4(sp)
        lui a4,%hi(g_q)
        lw a0,%lo(g_q)(a4)
        addi a2,sp,4
        addi a1,sp,8
        OSI 104
        lw ra,44(sp)
        addi sp,sp,48
        ret
        .size qpost6, .-qpost6
        .section .text.qcall6,"ax",@progbits
        .globl qcall6
        .type qcall6,@function
qcall6:
        addi sp,sp,-32
        sw ra,28(sp)
        lui a5,%hi(g_m)
        addi a5,a5,%lo(g_m)
        sw a5,8(sp)
        li a0,32
        addi a1,sp,8
        call qpost6
        lw ra,28(sp)
        addi sp,sp,32
        ret
        .size qcall6, .-qcall6
.else
        .section .text.qpost5,"ax",@progbits
        .globl qpost5
        .type qpost5,@function
qpost5:
        addi sp,sp,-48
        sw ra,44(sp)
        sw a0,8(sp)
        sw zero,12(sp)
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        sw a5,4(sp)
        lui a4,%hi(g_q)
        lw a0,%lo(g_q)(a4)
        addi a2,sp,4
        addi a1,sp,8
        OSI 104
        lw a0,4(sp)
        call ext_sink
        lw ra,44(sp)
        addi sp,sp,48
        ret
        .size qpost5, .-qpost5
.endif
        .section .bss.g_q,"aw",@nobits
        .globl g_q
g_q:    .zero 4
        .section .bss.g_m,"aw",@nobits
        .globl g_m
g_m:    .zero 16
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
        .section .bss.g_lvl,"aw",@nobits
        .globl g_lvl
g_lvl:  .zero 4
