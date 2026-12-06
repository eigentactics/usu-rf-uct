/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t BackOffCountGet(uint32_t arg)
{
    uint32_t index = 0;

    if (arg >= 10u && arg <= 17u)
        index = arg - 10u;
    else if (arg >= 20u && arg <= 27u)
        index = arg - 20u;

    const uintptr_t address = (uintptr_t)(0x60033d04u - 8u * index);
    return *(const volatile uint32_t *)address & 0xfffu;
}
