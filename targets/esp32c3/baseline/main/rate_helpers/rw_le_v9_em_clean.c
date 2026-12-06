/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_em_clean(uint32_t base, uint32_t count)
{
    for (uint32_t i = 0; i != count; ++i) {
        uint32_t address = base + (i << 2);
        *(volatile uint32_t *)(uintptr_t)address = 0;
    }

    return base;
}
