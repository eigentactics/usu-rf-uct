/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void get_fm_sar_dout(int16_t *, int16_t *);

typedef int32_t (*phy_power_fn)(int32_t, int32_t);

uint32_t get_power_db(uint32_t power)
{
    int16_t samples[2];

    get_fm_sar_dout(&samples[0], &samples[1]);

    phy_power_fn convert = (phy_power_fn)g_phyFuns->linear_to_db;
    uint32_t first = (uint32_t)convert(samples[0], 3);

    convert = (phy_power_fn)g_phyFuns->linear_to_db;
    uint32_t second = (uint32_t)convert(samples[1], 3);

    uint32_t low = (power + first - second) & UINT32_C(0xffff);
    return (low ^ UINT32_C(0x8000)) - UINT32_C(0x8000);
}
