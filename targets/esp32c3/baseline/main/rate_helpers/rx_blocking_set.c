/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

extern uint32_t set_rx_gain_table(uint32_t, uint32_t);

uint32_t rx_blocking_set(uint32_t arg)
{
    phy_param.param_flag &= UINT32_C(0xfffdfdbf);
    return set_rx_gain_table(UINT32_C(0x985), arg);
}
