/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

uint32_t rom2_write_pll_cap(uint32_t cap)
{
    typedef void (*write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*update_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);

    ((write_fn)g_phyFuns->i2c_write)(98u, 1u, 1u, cap & 0xffu);
    return ((update_fn)g_phyFuns->i2c_write_mask)(98u, 1u, 2u, 4u, 4u, cap >> 8);
}
