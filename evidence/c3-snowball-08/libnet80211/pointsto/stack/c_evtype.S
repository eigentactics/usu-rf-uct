# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --event-types controls (controls-retm.sh; the cnx_auth_done+0x520 shape). cad stores &g_obj into its
# 48-byte payload buffer at sp+96 (word sp+128), then calls wep (the wifi_event_post shape: base, id, data, size to
# OS-adapter slot 180, _event_post) with data = sp+96. evt_ctl.json declares id 4 as a pointer-free 48-byte payload.
#   CASE=1: id 4, size 48: no escape with --event-types (stack-read without);
#   CASE=2: id 5 (not declared): escape;
#   CASE=3: id 4, size 64 (larger than the declared type): escape;
#   CASE=4: id from cad's own argument (not a constant): escape;
#   CASE=5: id 4, size 48, but the payload also holds a frame address (sp+16 at sp+132): the frame falls back, and
#           &g_obj spilled at sp+40 after the call escapes with it.
#   CASE=6 (review 92): the same call to wep2, a body identical to wep that is not the declared wrapper: escape.
        .option nopic
        .section .text.cad,"ax",@progbits
        .globl cad
        .type cad,@function
cad:
        addi sp,sp,-176
        sw ra,172(sp)
        mv t2,a0
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        sw a5,128(sp)
        .if CASE == 5
        addi a5,sp,16
        sw a5,132(sp)
        .endif
        .if CASE == 2
        li a0,5
        .elseif CASE == 4
        mv a0,t2
        .else
        li a0,4
        .endif
        addi a1,sp,96
        .if CASE == 3
        li a2,64
        .else
        li a2,48
        .endif
        .if CASE == 6
        call wep2
        .else
        call wep
        .endif
        .if CASE == 5
        lui a5,%hi(g_obj2)
        addi a5,a5,%lo(g_obj2)
        sw a5,40(sp)
        .endif
        li a0,0
        lw ra,172(sp)
        addi sp,sp,176
        ret
        .size cad, .-cad

        .section .text.wep,"ax",@progbits
        .type wep,@function
wep:
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        addi sp,sp,-16
        mv a3,a2
        mv a2,a1
        mv a1,a0
        lui a0,%hi(g_base)
        lw a0,%lo(g_base)(a0)
        lw a5,180(a5)
        sw ra,12(sp)
        li a4,-1
        jalr a5
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size wep, .-wep

        .section .text.wep2,"ax",@progbits
        .type wep2,@function
wep2:
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        addi sp,sp,-16
        mv a3,a2
        mv a2,a1
        mv a1,a0
        lui a0,%hi(g_base)
        lw a0,%lo(g_base)(a0)
        lw a5,180(a5)
        sw ra,12(sp)
        li a4,-1
        jalr a5
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size wep2, .-wep2

        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 16
        .section .bss.g_obj2,"aw",@nobits
        .globl g_obj2
g_obj2: .zero 16
        .section .bss.g_base,"aw",@nobits
        .globl g_base
g_base: .zero 4
