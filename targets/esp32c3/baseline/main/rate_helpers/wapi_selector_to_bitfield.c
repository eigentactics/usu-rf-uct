/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t wapi_selector_to_bitfield(uint8_t *selector)
{
    uint32_t value = ((uint32_t)selector[0] << 24)
                   | ((uint32_t)selector[1] << 16)
                   | ((uint32_t)selector[2] << 8)
                   | (uint32_t)selector[3];

    if (value == UINT32_C(0x00147200))
        return UINT32_C(1);
    if (value == UINT32_C(0x00147201))
        return UINT32_C(0x400);
    return UINT32_C(0);
}
