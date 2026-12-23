# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --queue-items controls (controls-retm.sh; the pp_post+0x7e shape). qpost builds an 8-byte message at sp+8
# (word sp+12 = &g_in), spills &g_out at sp+20, and calls OS-adapter slot 104 (_queue_send_from_isr) with the queue
# handle, item = sp+8 and the woken flag at sp+4. The send site is qpost+0x32 (named in queue_ctl.json with size 8).
#   CASE=1: as above: g_in (in the item) escapes, g_out (outside it) does not, with --queue-items;
#   CASE=2: the message is posted with slot 112 (_queue_send_to_front) at the same site: still a listed send: as 1;
#   CASE=3: slot 120, which the control table declares as _set_isr (a retaining slot, not a queue send), at the same
#           site: the rule does not apply, the frame escapes.
        .option nopic
        .section .text.qpost,"ax",@progbits
        .globl qpost
        .type qpost,@function
qpost:
        addi sp,sp,-48
        sw ra,44(sp)
        sw a0,8(sp)
        lui a5,%hi(g_in)
        addi a5,a5,%lo(g_in)
        sw a5,12(sp)
        lui a5,%hi(g_out)
        addi a5,a5,%lo(g_out)
        sw a5,20(sp)
        sw zero,4(sp)
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lui a4,%hi(g_q)
        lw a0,%lo(g_q)(a4)
        .if CASE == 3
        lw a5,120(a5)
        .elseif CASE == 2
        lw a5,112(a5)
        .else
        lw a5,104(a5)
        .endif
        addi a2,sp,4
        addi a1,sp,8
        jalr a5
        lw ra,44(sp)
        addi sp,sp,48
        ret
        .size qpost, .-qpost
        .section .bss.g_q,"aw",@nobits
        .globl g_q
g_q:    .zero 4
        .section .bss.g_in,"aw",@nobits
        .globl g_in
g_in:   .zero 16
        .section .bss.g_out,"aw",@nobits
        .globl g_out
g_out:  .zero 16
