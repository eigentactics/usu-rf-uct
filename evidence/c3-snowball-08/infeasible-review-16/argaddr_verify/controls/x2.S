/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* member 2: a different local function also named cdup passes NULL */
  .section .text.cdup,"ax"
cdup: addi sp, sp, -16
  sw ra, 12(sp)
  li a0, 0
  call t_x_dup
  lw ra, 12(sp)
  addi sp, sp, 16
  ret
  .section .text.use2,"ax"
  .globl use2
use2: tail cdup
