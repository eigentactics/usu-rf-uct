/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* Controls for argaddr_verify.py. Callees t_*: site at offset 0 (`bnez a0`). */
  .section .bss.gsym,"aw",@nobits
  .globl gsym
gsym: .space 16
  .section .bss.gptr,"aw",@nobits
  .globl gptr
gptr: .space 4

/* positive: callers pass &stack, &gsym, and a nonnull param + 4 (chain) */
  .section .text.t_pos,"ax"
  .globl t_pos
t_pos: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.t_chain,"ax"
  .globl t_chain
t_chain: bnez a0, 1f
  ret
1: addi a0, a0, 4
  tail t_pos
  .section .text.c_pos,"ax"
  .globl c_pos
c_pos: addi sp, sp, -16
  sw ra, 12(sp)
  addi a0, sp, 4
  call t_pos
  lui a5, %hi(gsym)
  addi a0, a5, %lo(gsym)
  call t_pos
  mv a0, sp
  call t_chain
  lw ra, 12(sp)
  addi sp, sp, 16
  ret

/* negative 1: a caller passes a loaded pointer */
  .section .text.t_neg_load,"ax"
  .globl t_neg_load
t_neg_load: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_load,"ax"
  .globl c_neg_load
c_neg_load: lui a5, %hi(gptr)
  lw a0, %lo(gptr)(a5)
  tail t_neg_load

/* negative 2: address taken (stored as a function pointer) */
  .section .text.t_neg_taken,"ax"
  .globl t_neg_taken
t_neg_taken: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_taken,"ax"
  .globl c_neg_taken
c_neg_taken: addi sp, sp, -16
  sw ra, 12(sp)
  addi a0, sp, 0
  call t_neg_taken
  lui a5, %hi(t_neg_taken)
  addi a5, a5, %lo(t_neg_taken)
  lui a4, %hi(gptr)
  sw a5, %lo(gptr)(a4)
  lw ra, 12(sp)
  addi sp, sp, 16
  ret

/* negative 3: tested register redefined from memory before the site */
  .section .text.t_neg_redef,"ax"
  .globl t_neg_redef
t_neg_redef: lw a0, 0(a0)
  bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_redef,"ax"
  .globl c_neg_redef
c_neg_redef: addi a0, sp, 0
  tail t_neg_redef

/* negative 4: chained through a param that is NOT proven (its caller passes a load) */
  .section .text.t_neg_chain,"ax"
  .globl t_neg_chain
t_neg_chain: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.m_neg_chain,"ax"
  .globl m_neg_chain
m_neg_chain: tail t_neg_chain
  .section .text.c_neg_chain,"ax"
  .globl c_neg_chain
c_neg_chain: lui a5, %hi(gptr)
  lw a0, %lo(gptr)(a5)
  tail m_neg_chain

/* negative 5: &symbol whose base is not the HI20 lui of the same symbol (D3) */
  .section .text.t_neg_d3,"ax"
  .globl t_neg_d3
t_neg_d3: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_d3,"ax"
  .globl c_neg_d3
c_neg_d3: lui a5, %hi(gptr)
  lw a5, %lo(gptr)(a5)
  addi a0, a5, %lo(gsym)
  tail t_neg_d3

/* negative 6: one of two callers passes 0 */
  .section .text.t_neg_zero,"ax"
  .globl t_neg_zero
t_neg_zero: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_zero,"ax"
  .globl c_neg_zero
c_neg_zero: addi sp, sp, -16
  sw ra, 12(sp)
  addi a0, sp, 0
  call t_neg_zero
  li a0, 0
  call t_neg_zero
  lw ra, 12(sp)
  addi sp, sp, 16
  ret

/* ---- v2 controls (after infeasible-review-07) ---- */
  .weak wsym

/* negative 7 (C5 weak): &wsym where wsym is an undefined weak symbol */
  .section .text.t_neg_weak,"ax"
  .globl t_neg_weak
t_neg_weak: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_weak,"ax"
  .globl c_neg_weak
c_neg_weak: lui a5, %hi(wsym)
  addi a0, a5, %lo(wsym)
  tail t_neg_weak

/* negative 8 (C4 arg, call clobber): &stack set, another call, then the call with a0 unchanged */
  .section .text.t_neg_clobber,"ax"
  .globl t_neg_clobber
t_neg_clobber: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_clobber,"ax"
  .globl c_neg_clobber
c_neg_clobber: addi sp, sp, -16
  sw ra, 12(sp)
  addi a0, sp, 0
  call t_pos
  call t_neg_clobber
  lw ra, 12(sp)
  addi sp, sp, 16
  ret

/* negative 9 (C4 arg, mixed paths): &stack on one path, a loaded pointer on the other */
  .section .text.t_neg_mixed,"ax"
  .globl t_neg_mixed
t_neg_mixed: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_mixed,"ax"
  .globl c_neg_mixed
c_neg_mixed: addi sp, sp, -16
  sw ra, 12(sp)
  beqz a1, 2f
  addi a0, sp, 0
  j 3f
2: lui a5, %hi(gptr)
  lw a0, %lo(gptr)(a5)
3: call t_neg_mixed
  lw ra, 12(sp)
  addi sp, sp, 16
  ret

/* negative 10 (C2 not-taken, alias): t_neg_alias has an alias a_alias at the same address, called
   from elsewhere with NULL */
  .section .text.t_neg_alias,"ax"
  .globl t_neg_alias
  .globl a_alias
  .type t_neg_alias, @function
  .type a_alias, @function
t_neg_alias:
a_alias: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_alias,"ax"
  .globl c_neg_alias
c_neg_alias: addi sp, sp, -16
  sw ra, 12(sp)
  addi a0, sp, 0
  call t_neg_alias
  li a0, 0
  call a_alias
  lw ra, 12(sp)
  addi sp, sp, 16
  ret

/* negative 11 (C1 site-param): tested register defined by a relocated mv (an address) at the site */
  .section .text.t_neg_relmv,"ax"
  .globl t_neg_relmv
t_neg_relmv: lui a0, %hi(gsym)
  addi a0, a0, %lo(gsym)
  bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_relmv,"ax"
  .globl c_neg_relmv
c_neg_relmv: addi a0, sp, 0
  tail t_neg_relmv

/* negative 12 (C4 arg, addend): lui %hi(gsym+8) paired with addi %lo(gsym) */
  .section .text.t_neg_addend,"ax"
  .globl t_neg_addend
t_neg_addend: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_addend,"ax"
  .globl c_neg_addend
c_neg_addend: lui a5, %hi(gsym+8)
  addi a0, a5, %lo(gsym)
  tail t_neg_addend

/* negative 13 (C2 not-taken, section symbol): .text.t_neg_secsym referenced from data */
  .section .text.t_neg_secsym,"ax"
  .globl t_neg_secsym
t_neg_secsym: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_secsym,"ax"
  .globl c_neg_secsym
c_neg_secsym: addi a0, sp, 0
  tail t_neg_secsym
  .section .data.tbl,"aw"
  .word .text.t_neg_secsym

/* positive 3: tail call by `j` (R_RISCV_JAL/RVC_JUMP), resolved from the relocation */
  .section .text.t_pos_j,"ax"
  .globl t_pos_j
t_pos_j: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_pos_j,"ax"
  .globl c_pos_j
c_pos_j: addi a0, sp, 8
  j t_pos_j

/* ---- v3 controls (after infeasible-review-08) ---- */
/* negative 14 (C1, gap 6): the site's function has an indirect jr with no jump table */
  .section .text.t_neg_jr,"ax"
  .globl t_neg_jr
t_neg_jr: bnez a0, 1f
  lw a5, 0(a1)
  jr a5
1: ret
  .section .text.c_neg_jr,"ax"
  .globl c_neg_jr
c_neg_jr: addi a0, sp, 0
  tail t_neg_jr

/* negative 15 (C2): a data reference into the middle of the function from another section */
  .section .text.t_neg_mid,"ax"
  .globl t_neg_mid
t_neg_mid: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_neg_mid,"ax"
  .globl c_neg_mid
c_neg_mid: addi a0, sp, 0
  tail t_neg_mid
  .section .data.midref,"aw"
  .word t_neg_mid+4
