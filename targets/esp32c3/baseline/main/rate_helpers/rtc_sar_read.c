/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rtc_sar_read(void)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x60008830u;
    const uint32_t start = UINT32_C(1) << 17;
    const uint32_t done = UINT32_C(1) << 16;

    *reg = *reg | start;
    while ((*reg & done) == 0u) {
    }

    uint32_t result = *reg;
    *reg = *reg & ~start;
    return result & UINT32_C(0xffff);
}
