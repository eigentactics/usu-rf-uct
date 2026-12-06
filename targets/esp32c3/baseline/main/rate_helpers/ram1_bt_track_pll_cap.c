/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t phy_param_track_tot(uint32_t, uint32_t);

uint32_t ram1_bt_track_pll_cap(void)
{
    return phy_param_track_tot(0u, 1u);
}
