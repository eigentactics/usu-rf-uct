/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_co_bdaddr_compare(uint32_t a, uint32_t b)
{
    const volatile unsigned char *lhs =
        (const volatile unsigned char *)(uintptr_t)a;
    const volatile unsigned char *rhs =
        (const volatile unsigned char *)(uintptr_t)b;

    for (unsigned int i = 0; i < 6; ++i) {
        unsigned char left = lhs[i];
        unsigned char right = rhs[i];

        if (left != right)
            return 0;
    }

    return 1;
}
