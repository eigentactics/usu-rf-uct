/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* Reviewer-40 control: copy of esp_mesh_send's not-inited log idiom (retail 0x0-0x8a shape),
   with a planted computed-address store of 0 to +332 of the table read from extern g_osi_funcs_p. */
    .text
    .section .text.ctl_extern_store,"ax",@progbits
    .globl ctl_extern_store
ctl_extern_store:
    lui   a5,%hi(g_osi_funcs_p)
    lw    a5,%lo(g_osi_funcs_p)(a5)
    beqz  a5,1f
    addi  a4,a5,256
    li    a3,0
    sw    a3,76(a4)          # 256 + 76 = 332: no literal 332 anywhere
1:  ret
