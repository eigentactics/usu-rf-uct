/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int64_t __ashrdi3(int64_t value, int shift);

uint32_t ram_get_corr_power(void *output, uint32_t scale)
{
    volatile const uint32_t *const regs =
        (volatile const uint32_t *)(uintptr_t)0x60006000u;
    volatile uint32_t *const out = (volatile uint32_t *)output;

    const int32_t r148 = (int32_t)regs[0x148u / 4u];
    const int32_t r154 = (int32_t)regs[0x154u / 4u];
    const int32_t r14c = (int32_t)regs[0x14cu / 4u];
    const int32_t r150 = (int32_t)regs[0x150u / 4u];
    const int32_t r15c = (int32_t)regs[0x15cu / 4u];
    const int32_t r160 = (int32_t)regs[0x160u / 4u];
    const int32_t r164 = (int32_t)regs[0x164u / 4u];

    const int32_t x = (r148 >> 9) + (r154 >> 9);
    const int32_t y = (r14c >> 9) - (r150 >> 9);
    const int32_t u = r15c >> 8;
    const int32_t v = r160 >> 8;
    const int shift = (int32_t)((scale - 2u) << 1);

    out[0] = (uint32_t)(r164 >> ((scale - 3u) & 31u));
    out[1] = (uint32_t)__ashrdi3((int64_t)x * x + (int64_t)y * y, shift);

    const uint32_t result =
        (uint32_t)__ashrdi3((int64_t)u * u + (int64_t)v * v, shift);
    out[2] = result;
    return result;
}
