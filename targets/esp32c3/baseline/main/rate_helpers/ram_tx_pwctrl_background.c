/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t phy_param_track_tot(uint32_t, uint32_t);

uint32_t ram_tx_pwctrl_background(void)
{
    return phy_param_track_tot(1u, 0u);
}
