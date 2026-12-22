# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie: review 86's controls (its ctl/c_r86.S, unchanged below), run by controls-retm.sh.
# review 86 controls for pt-getie 59a12a0f (--a1-live, --su-quiet-frame, --su-copy-bounds)
#   CASE=1 (a1, indirect cascade): c calls h (leaves &g_obj in a1, returns), then f, which calls k through g_fp
#          (set by entry init); k hands its a1 to ext_sink. f never touches a1, so a1 from h reaches ext_sink:
#          g_obj must escape. Before ptsto resolves f's call, f reads no a1, so a1 looks dead after h.
#   CASE=2 (a1, non-tail chain): c1 sets a1=&g_obj, calls mid2 (non-tail: call pass1; ret), then hands a1 to
#          ext_sink: g_obj must escape (A1[mid2] true must make pass1's site in mid2 live, then A1[pass1]).
#   CASE=3 (quiet-frame, unknown offset): wlog stores its va_list address at an unknown own-frame offset
#          (sp+16 or sp+20), reloads sp+16 (a known slot S never saw written) and hands it to ext_sink: the
#          frame leaks, g_obj must escape.
#   CASE=4 (copy bound, other function): pm2 has its strcpy jr at +0xe like pm, but copies from a caller string
#          of unknown length; the bound names pm+0xe only: the frame escapes, g_obj must escape.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
.if CASE == 1
        .section .text.init,"ax",@progbits
        .globl init
        .type init,@function
init:
        lui a5,%hi(k)
        addi a5,a5,%lo(k)
        lui a4,%hi(g_fp)
        sw a5,%lo(g_fp)(a4)
        ret
        .size init, .-init
        .section .text.c,"ax",@progbits
        .globl c
        .type c,@function
c:
        addi sp,sp,-16
        sw ra,12(sp)
        call h
        call f
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c, .-c
        .section .text.h,"ax",@progbits
        .type h,@function
h:
        lui a1,%hi(g_obj)
        addi a1,a1,%lo(g_obj)
        li a0,0
        ret
        .size h, .-h
        .section .text.f,"ax",@progbits
        .type f,@function
f:
        addi sp,sp,-16
        sw ra,12(sp)
        lui a5,%hi(g_fp)
        lw a5,%lo(g_fp)(a5)
        jalr a5
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size f, .-f
        .section .text.k,"ax",@progbits
        .type k,@function
k:
        mv a0,a1
        tail ext_sink
        .size k, .-k
.endif
.if CASE == 2
        .section .text.c1,"ax",@progbits
        .globl c1
        .type c1,@function
c1:
        addi sp,sp,-16
        sw ra,12(sp)
        lui a1,%hi(g_obj)
        addi a1,a1,%lo(g_obj)
        li a0,0
        call mid2
        mv a0,a1
        call ext_sink
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size c1, .-c1
        .section .text.mid2,"ax",@progbits
        .type mid2,@function
mid2:
        addi sp,sp,-16
        sw ra,12(sp)
        call pass1
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size mid2, .-mid2
        .section .text.pass1,"ax",@progbits
        .type pass1,@function
pass1:
        li a0,0
        ret
        .size pass1, .-pass1
.endif
.if CASE >= 3
        .section .text.cad,"ax",@progbits
        .globl cad
        .type cad,@function
cad:
        addi sp,sp,-64
        sw ra,60(sp)
        li a0,0
        .if CASE == 4
        addi a1,sp,24
        lui a2,%hi(g_src)
        lw a2,%lo(g_src)(a2)
        call pm2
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
.endif
.if CASE == 3
        .section .text.wlog,"ax",@progbits
        .type wlog,@function
wlog:
        addi sp,sp,-80
        sw ra,60(sp)
        sw a4,64(sp)
        sw a5,68(sp)
        sw a6,72(sp)
        sw a7,76(sp)
        lui t1,%hi(g_lvl)
        lw t1,%lo(g_lvl)(t1)
        andi t0,t1,4
        add t0,t0,sp
        addi a3,sp,64
        sw a3,16(t0)
        OSI 336
        lw a0,16(sp)
        call ext_sink
        lw ra,60(sp)
        addi sp,sp,80
        ret
        .size wlog, .-wlog
.endif
.if CASE == 4
        .section .text.pm2,"ax",@progbits
        .type pm2,@function
pm2:
        .option push
        .option norvc
        mv a0,a1
        mv a1,a2
        .option pop
        c.nop
        tail strcpy
        .size pm2, .-pm2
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
.endif
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
        .section .bss.g_fp,"aw",@nobits
        .globl g_fp
g_fp:   .zero 4
        .section .bss.g_src,"aw",@nobits
        .globl g_src
g_src:  .zero 4
        .section .bss.g_lvl,"aw",@nobits
        .globl g_lvl
g_lvl:  .zero 4
