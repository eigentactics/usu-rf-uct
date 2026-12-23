# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/s3_addi38.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.s3_addi38,"ax",@progbits
    .globl s3_addi38
s3_addi38:
    addi a3,a0,38
    sh a1,0(a3)
    ret
