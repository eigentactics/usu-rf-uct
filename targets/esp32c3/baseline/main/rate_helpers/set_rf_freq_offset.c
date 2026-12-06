/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t set_rf_freq_offset(void);

/* Preserve a0–a2 on entry and pass sp + 12 in a3. */
__asm__(
    ".pushsection .text.set_rf_freq_offset,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl set_rf_freq_offset\n"
    ".type set_rf_freq_offset, @function\n"
    "set_rf_freq_offset:\n"
    "    addi sp, sp, -32\n"
    "    addi a3, sp, 12\n"
    "    sw ra, 28(sp)\n"
    "    call set_rfpll_freq\n"
    "    lw ra, 28(sp)\n"
    "    addi sp, sp, 32\n"
    "    ret\n"
    ".size set_rf_freq_offset, .-set_rf_freq_offset\n"
    ".popsection\n"
);
