/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void chip_v7_set_chan(uint32_t, uint32_t);

uint32_t set_chanfreq(uint32_t arg0, uint32_t arg1)
{
    typedef uint32_t (*chanfreq_callback_t)(uint32_t, uint32_t);

    chanfreq_callback_t callback = (chanfreq_callback_t)g_phyFuns->mhz2ieee;
    uint32_t result = callback(arg0, arg1);
    chip_v7_set_chan(result, arg1);
    return 0;
}
