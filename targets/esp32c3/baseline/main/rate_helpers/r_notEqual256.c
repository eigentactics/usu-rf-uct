/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_notEqual256(uint32_t lhs, uint32_t rhs)
{
    for (uint32_t offset = 0; offset < 34; offset += 2) {
        uint16_t left = *(const volatile uint16_t *)(uintptr_t)(lhs + offset);
        uint16_t right = *(const volatile uint16_t *)(uintptr_t)(rhs + offset);

        if (left != right)
            return 1;
    }

    return 0;
}
