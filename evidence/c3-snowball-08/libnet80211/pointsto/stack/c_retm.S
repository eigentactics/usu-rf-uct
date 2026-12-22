# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-getie --ret-uses 'read-bytes' controls (controls-retm.sh). rinit allocates a node (1008 bytes) and keeps it in
# g_cur. It stores global addresses into node fields around [600, 857), the 257 bytes the outside callers of getie
# may read: g_lo at +596 (before), g_in at +604 (inside), g_edge at +856 (the last word overlapping byte 856),
# g_past at +860 (after). A 64-byte buffer holding g_bin at +4 sits at node+8.
# getie (an entry, the esp_wifi_sta_get_ie shape) returns:
#   CASE=1: node+600 (an interior pointer at a known offset);
#   CASE=2: the same, and leakfn hands getie's address to an external (the claim is void);
#   CASE=3: the buffer loaded from node+8;
#   CASE=4: node + a0 (an unknown offset: the whole node's contents);
#   CASE=8: node+600 in a0 and the node in a1 (a1 is not covered by the claim: the node escapes).
# --null-edges controls (no --ret-uses), the node loaded from g_cur into a0:
#   CASE=5: beqz a0 to a ret (a0 is 0 there), else return 0: nothing escapes with the option;
#   CASE=6: bnez a0 past a ret (the fall-through ret has a0 == 0), else return 0: nothing escapes with the option;
#   CASE=7: beqz a0 to `li a0,0; ret`, the fall-through returns a0 (the node): it escapes either way.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .macro PUT sym, off
        lui a5,%hi(\sym)
        addi a5,a5,%lo(\sym)
        sw a5,\off(s0)
        .endm
        .section .text.rinit,"ax",@progbits
        .globl rinit
        .type rinit,@function
rinit:
        addi sp,sp,-16
        sw ra,12(sp)
        sw s0,8(sp)
        li a0,1008
        OSI 372
        mv s0,a0
        lui a5,%hi(g_cur)
        sw s0,%lo(g_cur)(a5)
        PUT g_lo, 596
        PUT g_in, 604
        PUT g_edge, 856
        PUT g_past, 860
        li a0,64
        OSI 372
        sw a0,8(s0)
        lui a5,%hi(g_bin)
        addi a5,a5,%lo(g_bin)
        sw a5,4(a0)
        lw s0,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size rinit, .-rinit

        .section .text.getie,"ax",@progbits
        .globl getie
        .type getie,@function
getie:
        lui a5,%hi(g_cur)
        lw a5,%lo(g_cur)(a5)
        .if CASE == 3
        lw a0,8(a5)
        .elseif CASE == 4
        add a0,a5,a0
        .elseif CASE == 8
        addi a0,a5,600
        mv a1,a5
        .elseif CASE == 5
        mv a0,a5
        beqz a0,1f
        li a0,0
1:      ret
        .elseif CASE == 6
        mv a0,a5
        bnez a0,1f
        ret
1:      li a0,0
        .elseif CASE == 7
        mv a0,a5
        beqz a0,1f
        ret
1:      li a0,0
        .else
        addi a0,a5,600
        .endif
        ret
        .size getie, .-getie
        .if CASE == 2
        .section .text.leakfn,"ax",@progbits
        .globl leakfn
        .type leakfn,@function
leakfn:
        lui a0,%hi(getie)
        addi a0,a0,%lo(getie)
        tail ext_sink
        .size leakfn, .-leakfn
        .endif
        .section .bss.g_cur,"aw",@nobits
        .globl g_cur
g_cur:  .zero 4
        .section .bss.g_lo,"aw",@nobits
        .globl g_lo
g_lo:   .zero 16
        .section .bss.g_in,"aw",@nobits
        .globl g_in
g_in:   .zero 16
        .section .bss.g_edge,"aw",@nobits
        .globl g_edge
g_edge: .zero 16
        .section .bss.g_past,"aw",@nobits
        .globl g_past
g_past: .zero 16
        .section .bss.g_bin,"aw",@nobits
        .globl g_bin
g_bin:  .zero 16
