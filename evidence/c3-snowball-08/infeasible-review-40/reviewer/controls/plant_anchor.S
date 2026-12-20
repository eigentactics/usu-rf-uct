/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* Reviewer-40 control: the same log idiom, but the table pointer is reached only through a
   section anchor (.LANCHOR0+8 == g_osi_funcs_p, defined in this member as in GCC section-anchor
   output), and the +332 store goes through a computed address: no symbol-name relocation on
   the load or the store, no literal 332. */
    .section .sdata,"aw"
    .align 2
.LANCHOR0:
    .word 1                  # neighbour_a
    .word 2                  # neighbour_b
    .globl g_osi_funcs_p
g_osi_funcs_p:
    .word 0
    .section .text.ctl_anchor_store,"ax",@progbits
    .globl ctl_anchor_store
ctl_anchor_store:
    lui   a4,%hi(.LANCHOR0)
    addi  a4,a4,%lo(.LANCHOR0)
    lw    a5,8(a4)           # = g_osi_funcs_p, via the anchor
    beqz  a5,1f
    addi  a5,a5,300
    sw    zero,32(a5)        # 300 + 32 = 332: planted _log_write = NULL
1:  ret
    .section .text.ctl_anchor_test,"ax",@progbits
    .globl ctl_anchor_test
ctl_anchor_test:             # a class-A/B style test reached only through the anchor
    lui   a4,%hi(.LANCHOR0+8)
    lw    a5,%lo(.LANCHOR0+8)(a4)
    beqz  a5,2f
    lw    a0,332(a5)
    beqz  a0,2f
2:  ret
