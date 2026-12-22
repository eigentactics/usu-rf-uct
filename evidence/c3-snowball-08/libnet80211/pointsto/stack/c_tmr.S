# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-stack --osi-timer-extent controls (controls-stack.sh). tmr_init: a fresh node n;
# _timer_setfn(&g_obj+40, tmr_cb, n); _timer_arm(&g_obj+40, 10, 0); _timer_disarm(&g_obj+40), the last as a tail
# jump (the ieee80211_ht_attach / ampdu_stop_age_timer shapes). The ETSTimer is embedded in g_obj: g_obj must not
# escape; n (the bound argument) must; tmr_cb runs from the timer context with n in a0 and writes node+0.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .section .text.tmr_init,"ax",@progbits
        .globl tmr_init
        .type tmr_init,@function
tmr_init:
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372                 # n = zalloc(1008)
        mv a2,a0
        lui a1,%hi(tmr_cb)
        addi a1,a1,%lo(tmr_cb)
        lui a0,%hi(g_obj+40)
        addi a0,a0,%lo(g_obj+40)
        OSI 236                 # _timer_setfn(&g_obj+40, tmr_cb, n)
        li a2,0
        li a1,10
        lui a0,%hi(g_obj+40)
        addi a0,a0,%lo(g_obj+40)
        OSI 224                 # _timer_arm(&g_obj+40, 10, 0)
        lw ra,12(sp)
        addi sp,sp,16
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lui a0,%hi(g_obj+40)
        addi a0,a0,%lo(g_obj+40)
        lw a5,228(a5)
        jr a5                   # _timer_disarm(&g_obj+40), a tail jump
        .size tmr_init, .-tmr_init

        .section .text.tmr_cb,"ax",@progbits
        .type tmr_cb,@function
tmr_cb:                         # (n): node+0 = 0
        sw zero,0(a0)
        ret
        .size tmr_cb, .-tmr_cb

        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
