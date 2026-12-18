/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* reviewer-16 gap controls for argaddr_verify v3 */
  .section .bss.gs,"aw",@nobits
  .globl gs
gs: .space 16

/* G1: self tail jump `j t_g1` re-enters with a0 = 0 */
  .section .text.t_g1,"ax"
  .globl t_g1
  .type t_g1,@function
t_g1: bnez a0, 1f
  li a0, -1
  ret
1: lw a1, 0(a0)
  li a0, 0
  beqz a1, 2f
  j t_g1
2: ret
  .size t_g1, .-t_g1
  .section .text.c_g1,"ax"
  .globl c_g1
  .type c_g1,@function
c_g1: addi sp, sp, -16
  addi a0, sp, 0
  addi sp, sp, 16
  tail t_g1
  .size c_g1, .-c_g1

/* G2: address of an absolute symbol whose value is 0 (defined in member g2.o) */
  .section .text.t_g2,"ax"
  .globl t_g2
  .type t_g2,@function
t_g2: bnez a0, 1f
  li a0, -1
1: ret
  .size t_g2, .-t_g2
  .section .text.c_g2,"ax"
  .globl c_g2
  .type c_g2,@function
c_g2: lui a5, %hi(zabs)
  addi a0, a5, %lo(zabs)
  tail t_g2
  .size c_g2, .-c_g2

/* G4: named (non-.L) local label as a loop back edge; the loop redefines a0 = 0 */
  .section .text.t_g4,"ax"
  .globl t_g4
  .type t_g4,@function
t_g4: addi sp, sp, -16
g4_loop: bnez a0, 1f
  li a0, -1
  addi sp, sp, 16
  ret
1: lw a1, 0(a0)
  li a0, 0
  bnez a1, 2f
  j g4_loop
2: addi sp, sp, 16
  ret
  .size t_g4, .-t_g4
  .section .text.c_g4,"ax"
  .globl c_g4
  .type c_g4,@function
c_g4: addi sp, sp, -16
  addi a0, sp, 0
  addi sp, sp, 16
  tail t_g4
  .size c_g4, .-c_g4

/* G3: switch table whose entries mix a .L label and a section-symbol+offset reference;
   case 1 redefines a0 = 0 and jumps back to the site */
  .section .text.t_g3,"ax"
  .globl t_g3
  .type t_g3,@function
t_g3: addi sp, sp, -16
.Lg3_site: bnez a0, 1f
  li a0, -1
  addi sp, sp, 16
  ret
1: lw a2, 0(a0)
  andi a2, a2, 1
  slli a2, a2, 2
  lui a3, %hi(g3_tab)
  addi a3, a3, %lo(g3_tab)
  add a3, a3, a2
  lw a3, 0(a3)
  jr a3
.Lg3_case0:
  addi sp, sp, 16
  ret
g3_case1:
  li a0, 0
  j .Lg3_site
  .size t_g3, .-t_g3
  .section .rodata.t_g3,"a"
g3_tab:
  .word .Lg3_case0
  .word .text.t_g3 + (g3_case1 - t_g3)
  .section .text.c_g3,"ax"
  .globl c_g3
  .type c_g3,@function
c_g3: addi sp, sp, -16
  addi a0, sp, 0
  addi sp, sp, 16
  tail t_g3
  .size c_g3, .-c_g3

/* G5: the body takes its own address (re-arms itself as a callback) */
  .section .bss.cbslot,"aw",@nobits
  .globl cbslot
cbslot: .space 4
  .section .text.t_g5,"ax"
  .globl t_g5
  .type t_g5,@function
t_g5: bnez a0, 1f
  li a0, -1
  ret
1: lui a5, %hi(t_g5)
  addi a5, a5, %lo(t_g5)
  lui a4, %hi(cbslot)
  sw a5, %lo(cbslot)(a4)
  ret
  .size t_g5, .-t_g5
  .section .text.c_g5,"ax"
  .globl c_g5
  .type c_g5,@function
c_g5: addi sp, sp, -16
  addi a0, sp, 0
  addi sp, sp, 16
  tail t_g5
  .size c_g5, .-c_g5
