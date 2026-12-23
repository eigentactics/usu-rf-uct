# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 92's single-pattern mutation control (its mut/o2_callret.S), appended to a copy of the archive by settim_check.py --controls
    .option nopic
    .section .text.o2_callret,"ax",@progbits
    .globl o2_callret
o2_callret:
    mv s0,a0
    li a0,0
    call ext_fn
    sw a0,12(s0)
    ret
