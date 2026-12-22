# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-stack --osi-tail controls (controls-stack.sh): an OS-adapter call made as a tail jump (the
# ieee80211_ampdu_stop_age_timer.isra.0 shape: a0 = &g_obj+588, `lw a5,SLOT(g_osi_funcs_p); jr a5`).
# CASE=1: slot 228 (_timer_disarm, keeps nothing): g_obj must not escape with --osi-tail.
# CASE=2: slot 400 (_queue_send, retains): g_obj escapes (osi-slot).
        .option nopic
        .section .text.disarm_tail,"ax",@progbits
        .globl disarm_tail
        .type disarm_tail,@function
disarm_tail:
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lui a0,%hi(g_obj+40)
        addi a0,a0,%lo(g_obj+40)
        .if CASE == 1
        lw a5,228(a5)
        .else
        lw a5,400(a5)
        .endif
        jr a5
        .size disarm_tail, .-disarm_tail
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
