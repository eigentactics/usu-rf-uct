/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original leaves a0 unchanged; the polled word is not the return value. */
__attribute__((naked))
uint32_t rw_le_v9_wait_4_kick_start(void)
{
    __asm__(
        "lui a4, 0x60031\n"
        "1:\n"
        "lw a5, 256(a4)\n"
        "bltz a5, 1b\n"
        "ret\n"
    );
}
