/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern void set_rf_freq_offset(uint32_t, uint32_t, uint32_t);
extern void set_chan_freq_sw_start(uint32_t, uint32_t, uint32_t);

typedef uint32_t (*rfpll_callback_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t set_channel_rfpll_freq(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    rfpll_callback_t callback = (rfpll_callback_t)g_phyFuns->chan_to_freq;
    uint32_t result = callback(arg0, arg1, arg2);
    uint32_t flags = phy_param.param_flag;

    if (flags & UINT32_C(0x20)) {
        set_chan_freq_sw_start((uint8_t)(result - UINT32_C(96)), arg2, arg1);
    } else {
        set_rf_freq_offset(arg1, result, arg2);
    }

    return result;
}
