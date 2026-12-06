/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t mesh_pm_set_null(uint32_t value, void *first, void *second)
{
    if (value != 0) {
        *(volatile unsigned char *)first = 1;
        *(volatile unsigned char *)second = 0;
    } else {
        *(volatile unsigned char *)second = 1;
        *(volatile unsigned char *)first = 0;
    }

    return value;
}
