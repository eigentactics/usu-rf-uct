/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

typedef uint32_t (*rfpll_poll_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t);

uint32_t wait_rfpll_cal_end(void)
{
    for (unsigned int i = 0; i < 100; ++i) {
        ets_delay_us(20);

        rfpll_poll_fn poll = (rfpll_poll_fn)g_phyFuns->i2c_read_mask;
        uint32_t result = poll(98, 1, 7, 1, 1);
        if (result != 0)
            return result;
    }

    return (uint32_t)phy_printf("error: pll_cal exceeds 2ms!!!\n");
}
