/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern uint32_t set_rfpll_freq(uint32_t, uint32_t, uint32_t, uint32_t *);

uint32_t phy_set_freq(uint32_t arg0, uint32_t arg1)
{
    uint32_t scratch[4];
    return set_rfpll_freq(phy_param.init_data_param[1], arg0, arg1, scratch);
}
