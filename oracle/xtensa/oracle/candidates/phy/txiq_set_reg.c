/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t txiq_set_reg(uint32_t value, uint32_t selector)
{
    uint8_t narrow = (uint8_t)selector;
    uint8_t byte = (uint8_t)value;
    int32_t signed_value = (int8_t)byte;
    int32_t limit = narrow != 0 ? 15 : 31;

    if (signed_value > limit) {
        byte = (uint8_t)limit;
    } else if (signed_value < -limit) {
        byte = (uint8_t)-limit;
    }
    if (narrow != 0) {
        REG(0x6000607c) = (REG(0x6000607c) & 0xffffffe0) | (byte & 0x1f);
    } else {
        REG(0x6000607c) = (REG(0x6000607c) & 0xfffff81f) | ((uint32_t)(byte & 0x3f) << 5);
    }
    return byte;
}
