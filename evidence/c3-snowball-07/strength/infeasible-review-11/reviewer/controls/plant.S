/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
    .section .text.planted_writer,"ax",@progbits
    .globl planted_writer
planted_writer:
    lui a5,%hi(g_pm)
    addi a5,a5,%lo(g_pm)
    addi a4,a5,8
    sb zero,6(a4)        # g_pm+14 via derived base
    sh zero,14(a5)       # halfword covering +14/+15
    ret
