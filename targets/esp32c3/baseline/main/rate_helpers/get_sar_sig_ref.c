/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "phy/phy_param.h"

typedef uint16_t sar_halfword __attribute__((__may_alias__));

uint32_t get_sar_sig_ref(uint32_t a0, uint32_t a1, uint32_t a2)
{
    const uint32_t base = phy_param.sar_dc_code;
    const uint32_t ref = phy_param.sar_ref_code;
    uint32_t result = (uint16_t)(a0 + 40u);
    uint16_t first = 0;

    if (result >= base) {
        result -= base;
        first = (uint16_t)result;
    }
    *(volatile sar_halfword *)(uintptr_t)a1 = first;
    *(volatile sar_halfword *)(uintptr_t)a2 =
        ref >= base ? (uint16_t)(ref - base) : 0;

    return result;
}
