# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 99: an entry stores its argument (an outside value, X) into g_ta+4, the handler word of a named table.
# A plain named table voids; a "closed" table only reports it (REGALIAS X) and drops the outside handler.
        .option nopic
        .globl c_aliasx
        .section .text.c_aliasx,"ax",@progbits
        .type c_aliasx,@function
c_aliasx:
        lui t1,%hi(g_ta)
        sw a0,%lo(g_ta+4)(t1)
        ret
        .size c_aliasx, .-c_aliasx
