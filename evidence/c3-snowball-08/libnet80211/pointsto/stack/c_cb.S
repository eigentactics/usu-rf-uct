# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-stack --cb-tables controls (controls-stack.sh). The hostap_input+0x682 shape: a holder word in a global
# (g_holder+4) that reg_cb fills with a table pointer handed in from outside and unreg_cb clears; user loads
# the holder, loads slot +8 of the table and calls it, with &g_obj left in a5 (not an argument of the slot
# function, which takes one scalar). CASE=1: as described. CASE=2: user passes &g_obj in a0 instead (the slot
# function's table entry retains a0: g_obj escapes). CASE=3: evil_cb also stores into the holder (not a
# permitted writer): the table is void and the call is unresolved again. CASE=4: an indexed store into g_holder
# whose index is zext.b of a parameter (--index: offsets 8..; never the holder word). CASE=5: an unlisted function
# stores only NULL into the holder (the holder still holds NULL or the table: applied). CASE=6: an unknown-index store
# smears g_holder: without smear_census the holder load also reads the smear and the call is unresolved; with it
# (cb_ctl_sc.json: the census covers unknown-offset writes) the table applies. CASE=7: user stores &g_obj in its
# frame and passes the frame address in a0 (the wps_funcs slot-0 shape): with cb_ctl_nr.json (the slot function
# reads a0 but does not retain it) g_obj does not escape; with cb_ctl.json (retained) it escapes via the frame.
        .option nopic
        .macro FN name
        .section .text.\name,"ax",@progbits
        .globl \name
        .type \name,@function
\name:
        .endm

FN reg_cb                       # g_holder.cb = tbl (from outside)
        lui a5,%hi(g_holder)
        addi a5,a5,%lo(g_holder)
        sw a0,4(a5)
        li a0,0
        ret
        .size reg_cb, .-reg_cb

FN unreg_cb                     # g_holder.cb = NULL
        lui a5,%hi(g_holder+4)
        sw zero,%lo(g_holder+4)(a5)
        li a0,0
        ret
        .size unreg_cb, .-unreg_cb

FN user                         # g_holder.cb->slot8(x), with &g_obj in a5
        addi sp,sp,-16
        sw ra,12(sp)
        lui a5,%hi(g_holder)
        addi a5,a5,%lo(g_holder)
        lw a4,4(a5)
        beqz a4,1f
        lw a4,8(a4)
        lui a5,%hi(g_obj)
        addi a5,a5,%lo(g_obj)
        .if CASE == 2
        mv a0,a5
        .elseif CASE == 7
        sw a5,4(sp)
        addi a0,sp,4
        .else
        li a0,7
        .endif
        jalr a4
1:      li a0,0
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size user, .-user

        .if CASE == 4
FN idx_store                    # g_holder.words[zext.b(a0) + 2] = 7: with --index never the holder word (+4)
        zext.b a0,a0
        addi a0,a0,2            # index 2..257 (ieee80211_set_appie's +156 shape)
        slli a0,a0,2
        lui a5,%hi(g_holder)
        addi a5,a5,%lo(g_holder)
        add a5,a5,a0
        li a1,7
        sw a1,0(a5)             # a non-NULL value
        li a0,0
        ret
        .size idx_store, .-idx_store
        .endif

        .if CASE == 5
FN clear_cb                     # an unlisted function that only stores NULL into the holder: the table stays
        lui a5,%hi(g_holder+4)
        sw zero,%lo(g_holder+4)(a5)
        li a0,0
        ret
        .size clear_cb, .-clear_cb
        .endif

        .if CASE == 6
FN smear_cb                     # (i, v): g_holder.words[i] = v at an unknown index (smeared into g_holder)
        slli a0,a0,2
        lui a5,%hi(g_holder)
        addi a5,a5,%lo(g_holder)
        add a5,a5,a0
        sw a1,0(a5)
        li a0,0
        ret
        .size smear_cb, .-smear_cb
        .endif

        .if CASE == 3
FN evil_cb                      # an unpermitted writer of the holder word
        lui a5,%hi(g_holder+4)
        sw a0,%lo(g_holder+4)(a5)
        li a0,0
        ret
        .size evil_cb, .-evil_cb
        .endif

        .section .bss.g_holder,"aw",@nobits
        .globl g_holder
g_holder: .zero 16
        .section .bss.g_obj,"aw",@nobits
        .globl g_obj
g_obj:  .zero 64
