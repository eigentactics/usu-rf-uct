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
#   CASE=10..13 a1 liveness (ruling 2026-12-21: a1 is caller-saved; a returned address is ignored only where a1 is
#          written before any read): 10 the caller keeps a1 (escape); 11 a1 reaches ign, which never reads it (no
#          escape); 12 a1 reaches keepa1, which stores it (escape); 13 ign passes a1 through untouched and the caller
#          keeps it (escape).
#   CASE=14,15 an indirect tail call through a function table (--fnptr resolves it): 14 to wr4, which only writes
#          4 bytes (no escape with --fnptr; the old frame escape without it); 15 to keep (escape).
#   CASE=16,17 the same through a heap table (zalloc'd and filled by tinit, which the analysis reaches after the
#          call site; the wdev_funcs_init/pp_wdev_funcs shape): 16 wr4 (no escape with --fnptr --auto-alloc
#          --zero-init), 17 keep (escape).
#   CASE=18,19 an OS-adapter slot passes only its declared arguments: 18 a stale address in a1 at a slot of arity 1
#          (no escape with --fnptr); 19 the address in a0 (escape).
#   CASE=20,21 (built with SPILL=24) --stack-subword-scalar: 20 the callee loads one byte of the node's slot (no
#          escape with the option, stack-read without); 21 the callee memcpy's the slot (a block read: escape either way).
#   CASE=23 (SPILL=28) a word load of the node's slot, only compared: still a frame read with the option.
#   CASE=22 (SPILL=24) the guard of --stack-subword-scalar: the callee reassembles the node's slot from byte loads
#          and keeps the word: the node escapes (stack-read) even with the option.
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
        .elseif CASE == 10
        mv a0,a1
        li a1,0
        call ret1               # the address comes back in a1 ...
        lui a5,%hi(g_keep)
        sw a1,%lo(g_keep)(a5)   # ... and the caller reads a1 and keeps it: the frame escapes
        .elseif CASE == 11
        mv a0,a1
        li a1,0
        call ret1               # the address comes back in a1 ...
        li a0,0
        call ign                # ... which ign never reads (a1 dead): no escape
        .elseif CASE == 12
        mv a0,a1
        li a1,0
        call ret1               # the address comes back in a1 ...
        li a0,0
        call keepa1             # ... and keepa1 stores its a1: the frame escapes
        .elseif CASE == 13
        mv a0,a1
        li a1,0
        call ret1               # the address comes back in a1 ...
        li a0,0
        call ign                # ... ign returns with a1 untouched ...
        lui a5,%hi(g_keep)
        sw a1,%lo(g_keep)(a5)   # ... and the caller keeps a1: the frame escapes
        .elseif CASE == 14
        mv a0,a1
        li a1,0
        call via_tbl            # calls g_tbl[0] = wr4 (writes 4 bytes): with --fnptr resolved, no escape
        .elseif CASE == 15
        mv a0,a1
        li a1,0
        call via_tbl            # calls g_tbl[0] = keep: the frame escapes
        .elseif CASE == 16 || CASE == 17
        mv a0,a1
        li a1,0
        call via_heap           # calls g_tptr[1], set by tinit (analysed after this function): 16 wr4, 17 keep
        .elseif CASE == 18
        li a0,16                # a1 = sp+24 stays in a1 ...
        call osicall            # ... into an OS-adapter slot of arity 1 (a0 only): no escape
        .elseif CASE == 19
        mv a0,a1
        li a1,0
        call osicall            # the address in a0 reaches a non-quiet adapter slot: escape
        .elseif CASE == 23
        mv a0,a1                # a1 = sp+24; the node's slot is sp+28 (SPILL=28)
        li a1,0
        call rdwc               # loads the slot's word and only compares it
        .elseif CASE == 22
        mv a0,a1                # a1 = sp+24, the node's slot (SPILL=24)
        li a1,0
        call rdw4               # reassembles the slot from its four bytes and keeps the word
        .elseif CASE == 20 || CASE == 21
        mv a0,a1                # a1 = sp+24; the node is spilled at SPILL(sp) (built with SPILL=24)
        li a1,0
        .if CASE == 20
        call rdb                # reads byte 0 of the node's slot
        .else
        call cpy4               # memcpy(g_dst, p, 4): copies the node's slot
        .endif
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

.if CASE == 14 || CASE == 15
FN via_tbl                      # (*g_tbl[0])(p), an indirect tail call
        lui a5,%hi(g_tbl)
        lw a5,%lo(g_tbl)(a5)
        jr a5
        .size via_tbl, .-via_tbl
        .section .data.g_tbl,"aw",@progbits
g_tbl:
        .if CASE == 14
        .word wr4
        .else
        .word keep
        .endif
.endif

.if CASE == 16 || CASE == 17
FN via_heap                     # (*g_tptr[1])(p): a table pointer in a global, the table on the heap
        lui a5,%hi(g_tptr)
        lw a5,%lo(g_tptr)(a5)
        lw t1,4(a5)
        jr t1
        .size via_heap, .-via_heap

FN tinit                        # g_tptr = zalloc(16); g_tptr[1] = wr4 (16) or keep (17)
        addi sp,sp,-16
        sw ra,12(sp)
        li a0,16
        OSI 372
        lui a5,%hi(g_tptr)
        sw a0,%lo(g_tptr)(a5)
        beqz a0,1f
        .if CASE == 16
        lui a4,%hi(wr4)
        addi a4,a4,%lo(wr4)
        .else
        lui a4,%hi(keep)
        addi a4,a4,%lo(keep)
        .endif
        sw a4,4(a0)
1:      li a0,0                 # returns nothing (an entry's return escapes)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size tinit, .-tinit
        .globl tinit
        .section .bss.g_tptr,"aw",@nobits
g_tptr: .zero 4
.endif

FN osicall                      # _wifi_malloc(a0) through g_osi_funcs_p slot 360 (arity 1); a1 untouched
        addi sp,sp,-16
        sw ra,12(sp)
        OSI 360
        li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size osicall, .-osicall

FN wr4                          # *(int *)p = 0
        sw zero,0(a0)
        ret
        .size wr4, .-wr4

FN keepa1                       # g_keep = a1
        lui a5,%hi(g_keep)
        sw a1,%lo(g_keep)(a5)
        ret
        .size keepa1, .-keepa1

FN rdb                          # return *(uint8_t *)p != 0 (the byte is only compared)
        lbu a5,0(a0)
        li a0,0
        beqz a5,1f
        li a0,1
1:      ret
        .size rdb, .-rdb

FN rdwc                         # return *(int *)(p + 4) != 0
        lw a5,4(a0)
        li a0,0
        beqz a5,1f
        li a0,1
1:      ret
        .size rdwc, .-rdwc

FN rdw4                         # g_dst = p[0] | p[1] << 8 | p[2] << 16 | p[3] << 24
        lbu a5,0(a0)
        lbu a4,1(a0)
        slli a4,a4,8
        or a5,a5,a4
        lbu a4,2(a0)
        slli a4,a4,16
        or a5,a5,a4
        lbu a4,3(a0)
        slli a4,a4,24
        or a5,a5,a4
        lui a4,%hi(g_dst)
        sw a5,%lo(g_dst)(a4)
        ret
        .size rdw4, .-rdw4

FN cpy4                         # memcpy(g_dst, p, 4)
        addi sp,sp,-16
        sw ra,12(sp)
        mv a1,a0
        lui a0,%hi(g_dst)
        addi a0,a0,%lo(g_dst)
        li a2,4
        call memcpy
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size cpy4, .-cpy4
        .section .bss.g_dst,"aw",@nobits
g_dst:  .zero 4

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
