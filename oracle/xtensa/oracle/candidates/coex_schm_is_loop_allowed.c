/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));   /* its real alignment: GCC keeps the 16/32-bit accesses whole (round 12) */

uint32_t coex_schm_is_loop_allowed(void)
{
    uint32_t count = 0;

    if (*(const uint16_t *)(coex_schm_env + 6))
        count++;
    if (*(const uint32_t *)(coex_schm_env + 8))
        count++;
    if (*(const uint16_t *)(coex_schm_env + 56))
        count++;
    if (*(const uint16_t *)(coex_schm_env + 60))
        count++;
    return count >= 2;
}
