# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# --ret-uses controls (controls-stack.sh). getp, an entry named outside, returns &g_obj (the
# esp_wifi_get_appie_internal shape). ret_ctl.json says its outside callers only test the result against NULL:
# g_obj then does not escape. CASE=2: leakfn also hands getp's address to an external: outside code may call it
# from anywhere, so the return escapes again.
        .option nopic
        .section .text.getp,"ax",@progbits
        .globl getp
        .type getp,@function
getp:
        lui a0,%hi(g_obj)
        addi a0,a0,%lo(g_obj)
        ret
        .size getp, .-getp
        .if CASE == 2
        .section .text.leakfn,"ax",@progbits
        .globl leakfn
        .type leakfn,@function
leakfn:
        lui a0,%hi(getp)
        addi a0,a0,%lo(getp)
        tail ext_sink
        .size leakfn, .-leakfn
        .endif
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
