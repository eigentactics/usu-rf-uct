/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern const uint8_t rodata_CSWTCH_26[42];   /* retail static table in .rodata.CSWTCH$26 */

uint32_t coex_core_timer_idx_get(uint32_t event)
{
    if (event - 1 > 41)
        return 255;
    return rodata_CSWTCH_26[event - 1];
}
