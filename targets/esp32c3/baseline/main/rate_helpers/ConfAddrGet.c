/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ConfAddrGet(uint32_t selector)
{
    uint32_t index = selector - UINT32_C(11);

    if (index <= UINT32_C(6))
        return UINT32_C(0x60033cfc) - UINT32_C(8) * index;

    return UINT32_C(0x60033d04);
}
