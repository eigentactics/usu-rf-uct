/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void ets_delay_us(uint32_t us);

uint32_t force_txrx_off(uint32_t enable)
{
    uint8_t on = (uint8_t)enable;
    uint32_t kept = REG(0x60006110) & 0xfffff0ff;

    if (on != 0) {
        REG(0x60006110) = kept | 0x800;
        ets_delay_us(1);
        REG(0x60006110) = (REG(0x60006110) & 0xfffff0ff) | 0xa00;
    } else {
        REG(0x60006110) = kept | 0x200;
        ets_delay_us(1);
        REG(0x60006110) = REG(0x60006110) & 0xfffff0ff;
    }
    ets_delay_us(1);
    return on;
}
