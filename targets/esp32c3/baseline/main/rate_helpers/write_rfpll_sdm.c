/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

typedef uint32_t (*rfpll_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t write_rfpll_sdm(uint32_t addr)
{
    const volatile uint8_t *sdm = (const volatile uint8_t *)(uintptr_t)addr;

    ((rfpll_write_fn)g_phyFuns->i2c_write)(99u, 1u, 0u, 7u);
    ((rfpll_write_fn)g_phyFuns->i2c_write)(99u, 1u, 3u, sdm[0]);
    ((rfpll_write_fn)g_phyFuns->i2c_write)(99u, 1u, 4u, sdm[1]);
    ((rfpll_write_fn)g_phyFuns->i2c_write)(99u, 1u, 5u, sdm[2]);
    return ((rfpll_write_fn)g_phyFuns->i2c_write)(99u, 1u, 0u, 23u);
}
