/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged, so the ABI return value is the
   incoming contents of a0 despite the void parameter list. */
__attribute__((naked))
uint32_t rw_bt_v9_wait_4_kick_start(void)
{
    __asm__ volatile (
        "lui a4, 0x60031\n"
        "1:\n"
        "lw a5, 1280(a4)\n"
        "bltz a5, 1b\n"
        "ret\n"
    );
}
