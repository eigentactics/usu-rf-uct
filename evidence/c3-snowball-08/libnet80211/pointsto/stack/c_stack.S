# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-stack controls (stack/controls-stack.sh). One scenario per assembly, chosen with --defsym CASE=n, so that
# no scenario's escapes feed another's. A node comes from the OS-adapter slot 372 (size 1008).
#   CASE=1 negative (the hostap_input pattern): the caller spills a node and passes sp+24 to get_mac, which only
#          memcpy's 6 bytes into it; after the call it spills &g_obj. Neither the node nor g_obj may escape.
#   CASE=2 positive: keep() stores the pointer into a global (retain): the frame must still escape.
#   CASE=3 positive: rd() loads the word at p+4 (= the node slot when SPILL=28) and hands it to an external:
#          the node must escape (stack-read). With the default SPILL=20 it reads another slot: no escape.
#   CASE=4 positive: retp() returns the pointer, and the caller stores what it returns into a global: the frame
#          escapes (the returned value is a stack address at an unknown offset).
#   CASE=5 positive: ind() passes the pointer to an indirect call: fallback.
#   CASE=7 (shared-path soundness fix, with or without the option): memcpy of a node pointer into a never-stored
#          frame slot; the reload through it must be a node+40 writer.
#   CASE=9 ret1() returns the address in a1 only and the caller keeps a0: no escape (returns are per register).
#   CASE=8 an unknown-offset stack address in a register the callee never uses: refined, no escape.
#   CASE=6 write join: wr() stores a word loaded through an untracked pointer (X | ESC, and ESC holds the node
#          because leak() hands one to an external) into p; the caller reloads it and writes node+40 through it.
        .option nopic
        .macro OSI slot
        lui a5,%hi(g_osi_funcs_p)
        lw a5,%lo(g_osi_funcs_p)(a5)
        lw a5,\slot(a5)
        jalr a5
        .endm
        .macro FN name              # local: only caller is an external entry, so callee parameters come only from it
        .section .text.\name,"ax",@progbits
        .type \name,@function
\name:
        .endm
        .ifndef SPILL
        .set SPILL, 20
        .endif

        .globl caller
FN caller                       # spill a node at SPILL(sp), pass sp+24 to the callee, spill &g_obj, write node+0
        addi sp,sp,-48
        sw ra,44(sp)
        li a0,1008
        OSI 372
        sw a0,SPILL(sp)
        li a0,0
        addi a1,sp,24
        .if CASE == 1
        call get_mac
        .elseif CASE == 2
        mv a0,a1
        li a1,0                 # the address only in a0
        call keep
        .elseif CASE == 3
        mv a0,a1
        li a1,0                 # the address only in a0
        call rd
        .elseif CASE == 4
        mv a0,a1
        li a1,0                 # the address only in a0
        call retp
        lui a5,%hi(g_keep)
        sw a0,%lo(g_keep)(a5)   # the returned frame address is kept: the frame escapes
        .elseif CASE == 5
        mv a0,a1
        li a1,0                 # the address only in a0
        call ind
        .elseif CASE == 9
        mv a0,a1
        li a1,0
        call ret1               # the address comes back only in a1, which is dead here
        lui a5,%hi(g_keep)
        sw a0,%lo(g_keep)(a5)   # a0 (a scalar) is kept: no escape
        .elseif CASE == 8
        li a2,4
        add a1,a1,a2            # a stack address at an unknown offset (as a stale a1 after a call that may return it)
        call ign                # ign never uses a1: no escape
        .elseif CASE == 7
        lw a5,SPILL(sp)
        lui a4,%hi(g_hold)
        sw a5,%lo(g_hold)(a4)   # g_hold = node
        addi a0,sp,24
        lui a1,%hi(g_hold)
        addi a1,a1,%lo(g_hold)
        li a2,4
        call memcpy             # copies the node pointer into sp+24
        lw a5,24(sp)
        sw zero,40(a5)          # a node+40 writer (shared-path fix: the copied content is in the slot)
        .else
        mv a0,a1
        li a1,0
        call wr
        lw a5,24(sp)            # what wr stored
        sw zero,40(a5)          # a node+40 writer only if the write join keeps X | ESC in the slot
        .endif
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        sw a5,8(sp)             # spill &g_obj after the call (hostap_input+0x64)
        lw a0,SPILL(sp)
        sw zero,0(a0)           # node+0
        lw a5,8(sp)
        sw zero,16(a5)          # g_obj+16
        li a0,0
        lw ra,44(sp)
        addi sp,sp,48
        ret
        .size caller, .-caller

FN get_mac                      # (ifx, buf): memcpy(buf, g_mac, 6); return 1
        addi sp,sp,-16
        sw ra,12(sp)
        mv a0,a1
        lui a1,%hi(g_mac)
        addi a1,a1,%lo(g_mac)
        li a2,6
        call memcpy
        lw ra,12(sp)
        addi sp,sp,16
        li a0,1
        ret
        .size get_mac, .-get_mac

FN keep                         # g_keep = p
        lui a5,%hi(g_keep)
        sw a0,%lo(g_keep)(a5)
        ret
        .size keep, .-keep

FN rd                           # ext_sink(*(p + 4))
        lw a0,4(a0)
        tail ext_sink
        .size rd, .-rd

FN retp                         # return p
        ret
        .size retp, .-retp

FN ind                          # (*g_fp)(p)
        lui a5,%hi(g_fp)
        lw a5,%lo(g_fp)(a5)
        jr a5
        .size ind, .-ind

FN ret1                         # a1 = p, a0 = 0
        mv a1,a0
        li a0,0
        ret
        .size ret1, .-ret1

FN ign                          # ignores a1
        li a0,0
        ret
        .size ign, .-ign

FN wr                           # *p = *g_ptr (an untracked load: X | ESC)
        lui a5,%hi(g_ptr)
        lw a5,%lo(g_ptr)(a5)
        lw a5,0(a5)
        sw a5,0(a0)
        ret
        .size wr, .-wr

.if CASE == 6
FN leak                         # ext_sink(new node): the node type is in ESC
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,1008
        OSI 372
        call ext_sink
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size leak, .-leak
        .endif

        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
        .section .bss.g_keep,"aw",@nobits
g_keep: .zero 4
        .section .bss.g_fp,"aw",@nobits
g_fp:   .zero 4
        .section .bss.g_hold,"aw",@nobits
g_hold: .zero 4
        .section .bss.g_ptr,"aw",@nobits
g_ptr:  .zero 4
        .section .rodata.g_mac,"a"
g_mac:  .byte 1,2,3,4,5,6
