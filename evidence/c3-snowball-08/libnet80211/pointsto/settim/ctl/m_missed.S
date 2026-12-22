# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 89's mutation control r89_missed (its mut/m_missed.S), appended to a copy of the archive by settim_check.py --controls
    .section .text.r89_missed,"ax",@progbits
    .globl r89_missed
r89_missed:
    sb   a1,38(a0)
    sw   a2,36(a0)
    addi a3,a0,38
    sh   a1,0(a3)
    li   a5,16
    sw   a5,12(a0)
    lw   a4,12(a0)
    lui  a6,0
    addi a6,a6,48
    or   a4,a4,a6
    sw   a4,12(a0)
    ret
