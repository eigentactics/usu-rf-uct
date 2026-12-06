/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
/* Firmware dependencies for the isolated RV32 verifier. */
.section .text.memcpy,"ax",@progbits
.global memcpy
.type memcpy, @function
memcpy:
    mv t0, a0
1:
    beqz a2, 2f
    lbu t1, 0(a1)
    sb t1, 0(t0)
    addi t0, t0, 1
    addi a1, a1, 1
    addi a2, a2, -1
    j 1b
2:
    ret
.size memcpy, .-memcpy

.section .text.chm_get_current_band,"ax",@progbits
.weak chm_get_current_band
.type chm_get_current_band, @function
chm_get_current_band:
    lui a0, %hi(test_band)
    lw a0, %lo(test_band)(a0)
    ret
.size chm_get_current_band, .-chm_get_current_band
