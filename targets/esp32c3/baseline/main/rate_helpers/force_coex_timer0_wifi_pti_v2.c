/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t force_coex_timer0_wifi_pti_v2(uint32_t pti)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600350a8);
    uint32_t value = (*reg & UINT32_C(0xf0ffffff)) |
                     ((pti & UINT32_C(0x0f)) << 24);

    *reg = value;
    return value;
}
