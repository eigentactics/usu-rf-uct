/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern void set_rfpll_freq(uint32_t, uint32_t, uint32_t, uint32_t);

typedef uint32_t (*phy_callback_t)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);

uint32_t get_rf_freq_cap(uint32_t arg0, uint32_t arg1,
                         uint32_t arg2, uint32_t out_addr)
{
    uint8_t *out = (uint8_t *)(uintptr_t)out_addr;

    set_rfpll_freq(phy_param.init_data_param[1], arg0, arg1, arg2);

    uint32_t first = ((phy_callback_t)g_phyFuns->i2c_read_mask)(
        98u, 1u, 5u, 7u, 0u);
    out[0] = (uint8_t)first;

    uint32_t high = ((phy_callback_t)g_phyFuns->i2c_read_mask)(
        98u, 1u, 7u, 2u, 2u);
    uint32_t low = ((phy_callback_t)g_phyFuns->i2c_read_mask)(
        98u, 1u, 6u, 3u, 0u);
    out[1] = (uint8_t)((high << 4) | low | 0x80u);

    return low;
}
