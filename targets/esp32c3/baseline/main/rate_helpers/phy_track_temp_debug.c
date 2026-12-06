/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

uint32_t phy_track_temp_debug(uint32_t debug_flag, uint32_t track_temp)
{
    phy_param.track_temp_debug_flag = (uint8_t)debug_flag;
    phy_param.track_temp_delta = (uint8_t)track_temp;
    return debug_flag;
}
