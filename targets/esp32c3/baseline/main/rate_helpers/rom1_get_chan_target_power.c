/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

uint32_t rom1_get_chan_target_power(uint32_t arg0, uint32_t arg1,
                                    uint32_t arg2, uint32_t arg3,
                                    uint32_t arg4, uint32_t arg5,
                                    uint32_t arg6)
{
    _Alignas(uint32_t) uint8_t limits[4] = {0x52, 0x52, 0x52, 0x52};
    typedef void (*get_limits_fn)(uint32_t, uint8_t *, uint32_t, uint32_t);

    if (arg4 == 1) {
        get_limits_fn get_limits = (get_limits_fn)g_phyFuns->get_rate_fcc_index;
        get_limits(arg0, limits, arg5, arg6);
    }

    volatile uint8_t *dst = (volatile uint8_t *)(uintptr_t)arg2;
    const volatile uint8_t *src = (const volatile uint8_t *)(uintptr_t)arg3;
    const volatile uint8_t *offset = &phy_param.chan_pwr_backoff;
    uint32_t last_offset = 0;

    for (unsigned i = 0; i < 14; ++i) {
        uint8_t input = src[i];
        dst[i] = input;

        unsigned group = i < 2 ? 0 : i < 6 ? 1 : i < 10 ? 2 : 3;
        last_offset = *offset;
        uint8_t limit = (uint8_t)(limits[group] - last_offset);

        if ((int8_t)limit < (int8_t)input)
            dst[i] = limit;

        if ((int32_t)arg1 < (int8_t)dst[i])
            dst[i] = (uint8_t)arg1;
    }

    return last_offset;
}
