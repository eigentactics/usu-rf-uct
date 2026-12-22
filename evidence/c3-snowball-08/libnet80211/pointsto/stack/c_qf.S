# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --su-quiet-frame and --su-copy-bounds controls (controls-retm.sh; the cnx_auth_done shapes). cad passes its
# frame buffer sp+24 to a callee, then spills &g_obj at sp+40; if the callee's summary is not plain the frame
# escapes, and g_obj with it (spill-to-escaped-stack).
#   CASE=1: wlog (the wifi_log shape) spills a4..a7 at sp+64.., stores the va_list address sp+64 at sp+20 and hands
#           it to adapter slot 336 (_log_writev, quiet): no escape with --su-quiet-frame;
#   CASE=2: as 1, but wlog also hands sp+64 to slot 400 (_queue_send, not quiet): escape;
#   CASE=3: as 1, but wlog also stores sp+64 into a global: escape;
#   CASE=4: as 1, but wlog reloads sp+20 and hands it to an external: escape;
#   CASE=5: pm (the ieee80211_phy_mode_show shape) strcpy's a constant string into its a1 (cad's buffer) as a tail
#           call; with the reviewed bound (6 bytes at pm's jr) the summary is plain: no escape with --su-copy-bounds;
#   (with qf_ctl_wrong.json, whose entry names pm's auipc, not its jr, the bound is unused: escape.)
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .section .text.cad,"ax",@progbits
        .globl cad
        .type cad,@function
cad:
        addi sp,sp,-64
        sw ra,60(sp)
        li a0,0
        .if CASE >= 5
        addi a1,sp,24
        call pm
        .else
        li a1,0
        li a2,1
        li a3,0
        addi a4,sp,24
        call wlog
        .endif
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        sw a5,40(sp)
        li a0,0
        lw ra,60(sp)
        addi sp,sp,64
        ret
        .size cad, .-cad

        .section .text.wlog,"ax",@progbits
        .type wlog,@function
wlog:
        addi sp,sp,-80
        sw ra,60(sp)
        sw a4,64(sp)
        sw a5,68(sp)
        sw a6,72(sp)
        sw a7,76(sp)
        addi a3,sp,64
        sw a3,20(sp)
        .if CASE == 3
        lui a5,%hi(g_keep)
        sw a3,%lo(g_keep)(a5)
        .endif
        OSI 336
        .if CASE == 2
        addi a0,sp,64
        OSI 400
        .endif
        .if CASE == 4
        lw a0,20(sp)
        call ext_sink
        .endif
        lw ra,60(sp)
        addi sp,sp,80
        ret
        .size wlog, .-wlog

        .section .text.pm,"ax",@progbits
        .type pm,@function
pm:
        mv a0,a1
        lui a1,%hi(g_str)
        addi a1,a1,%lo(g_str)
        tail strcpy
        .size pm, .-pm

        .section .rodata.g_str,"a",@progbits
g_str:  .string "abcde"
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
        .section .bss.g_keep,"aw",@nobits
        .globl g_keep
g_keep: .zero 4
