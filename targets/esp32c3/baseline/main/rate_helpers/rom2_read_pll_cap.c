/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

typedef uint32_t (*pll_read_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*pll_read_field_fn)(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t);

uint32_t rom2_read_pll_cap(void)
{
    uint32_t first = ((pll_read_fn)g_phyFuns->i2c_read)(98, 1, 5);
    uint32_t second = ((pll_read_field_fn)g_phyFuns->i2c_read_mask)(98, 1, 7, 2, 2);

    return (first + (second << 8)) & UINT32_C(0xffff);
}
