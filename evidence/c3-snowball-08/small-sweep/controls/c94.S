# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Reviewer's controls (infeasible-review 94, 2026-12-22)
# review-94 controls for argtests.py / callconst.py / pathconst.py
        .option norelax
        .macro FN name
        .section .text.\name,"ax",@progbits
        .globl \name
        .type \name,@function
\name:
        .endm
# --- argtests ---
FN at_call              # site 0x8: a0 is a call result -> expect other
        mv s1,a0
        call ext
        beqz a0,1f
        ret
1:      ret
FN at_load              # a0 overwritten by a load -> expect other
        lw a0,0(a0)
        beqz a0,1f
        ret
1:      ret
FN at_copy              # s1 copy of a1, across a call -> expect arg-zero a1
        mv s1,a1
        call ext
        beqz s1,1f
        ret
1:      ret
FN at_join              # a0 or a load on two paths -> expect other
        lw a4,0(a1)
        beqz a4,2f
        lw a0,4(a1)
2:      beqz a0,1f
        ret
1:      ret
# --- pathconst (entered with a0 = 5) ---
FN pc_join              # a5 in {5,7} at site -> both arms
        li a5,5
        lw a4,0(a1)
        beqz a4,2f
        li a5,7
2:      beq a5,a0,1f
        ret
1:      ret
FN pc_call              # a5 clobbered by call -> both arms
        mv s0,a0
        li a5,5
        call ext
        beq a5,s0,1f
        ret
1:      ret
FN pc_prune             # a0 = 5 vs li 5 -> taken arm only (positive control)
        li a5,5
        beq a5,a0,1f
        ret
1:      ret
FN pc_loop              # loop counter from a0: site reached with a0, a0+1, ... -> both arms
        mv a5,a0
2:      addi a5,a5,1
        li a4,9
        bne a5,a4,2b
        li a4,10
        beq a5,a4,1f
        ret
1:      ret
FN pc_reach             # site reached only if a0 != 5 -> site unreached under 5
        li a5,5
        beq a0,a5,1f
        beqz a1,1f
        ret
1:      ret
# --- callconst callers (value of a0 at each call) ---
FN cc_join              # expect 1 | 2
        li a0,1
        lw a4,0(a1)
        beqz a4,2f
        li a0,2
2:      call pc_join
        ret
FN cc_load              # expect ?
        lw a0,0(a1)
        call pc_join
        ret
FN cc_clob              # expect ? (a0 clobbered by the first call)
        li a0,3
        call ext
        call pc_join
        ret
FN cc_entry             # expect entry:a0
        call pc_join
        ret
FN cc_addi              # expect 7
        li a5,3
        addi a0,a5,4
        call pc_join
        ret
