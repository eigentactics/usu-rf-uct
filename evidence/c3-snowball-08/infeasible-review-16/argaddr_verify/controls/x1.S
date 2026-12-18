/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* reviewer-08 extra controls for argaddr_verify v2 (member 1) */
  .section .text.t_x_dup,"ax"
  .globl t_x_dup
t_x_dup: bnez a0, 1f
  li a0, -1
1: ret
/* local caller named cdup passes &stack */
  .section .text.cdup,"ax"
cdup: addi sp, sp, -16
  sw ra, 12(sp)
  addi a0, sp, 0
  call t_x_dup
  lw ra, 12(sp)
  addi sp, sp, 16
  ret
  .section .text.use1,"ax"
  .globl use1
use1: tail cdup

/* strong undefined object symbol, defined nowhere */
  .section .text.t_x_undef,"ax"
  .globl t_x_undef
t_x_undef: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_x_undef,"ax"
  .globl c_x_undef
c_x_undef: lui a5, %hi(nowhere_sym)
  addi a0, a5, %lo(nowhere_sym)
  tail t_x_undef

/* callee also called via its section symbol (local label) from another section with 0 */
  .section .text.t_x_sec,"ax"
  .globl t_x_sec
t_x_sec:
.Lxsec_entry: bnez a0, 1f
  li a0, -1
1: ret
  .section .text.c_x_sec_ok,"ax"
  .globl c_x_sec_ok
c_x_sec_ok: addi sp, sp, -16
  addi a0, sp, 0
  tail t_x_sec
  .section .text.c_x_sec_bad,"ax"
  .globl c_x_sec_bad
c_x_sec_bad: addi sp, sp, -16
  sw ra, 12(sp)
  li a0, 0
  call .Lxsec_entry
  lw ra, 12(sp)
  addi sp, sp, 16
  ret
