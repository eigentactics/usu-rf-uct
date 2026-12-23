# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/o5_copyother.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.o5_copyother,"ax",@progbits
    .globl o5_copyother
o5_copyother:
    lw a5,12(a1)
    sw a5,12(a0)
    ret
