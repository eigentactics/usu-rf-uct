/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t sc_pkg_cmp(uint8_t *pkg, uint32_t arg1, uint32_t arg2,
                    uint32_t arg3, uint32_t expected)
{
    (void)arg1;
    (void)arg2;
    (void)arg3;

    uint32_t value = (uint32_t)pkg[0] | ((uint32_t)pkg[1] << 8);
    return value != expected;
}
