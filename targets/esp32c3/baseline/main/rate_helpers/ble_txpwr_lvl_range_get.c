/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t ble_txpwr_lvl_range_get(uint32_t first, uint32_t second)
{
    typedef uint32_t (*range_get_fn)(uint32_t, uint32_t);
    range_get_fn get_range = (range_get_fn)r_modules_funcs_p[960 / 4];
    uint32_t result = get_range(first, second);
    const unsigned char *range = (const unsigned char *)(uintptr_t)result;

    if (first != 0)
        *(unsigned char *)(uintptr_t)first = range[1];

    if (second != 0)
        *(unsigned char *)(uintptr_t)second = range[0];

    return result;
}
