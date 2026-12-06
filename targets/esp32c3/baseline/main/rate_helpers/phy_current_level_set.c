/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"

uint32_t phy_current_level_set(uint32_t level)
{
    phy_param.current_level = (uint8_t)level;
    return level;
}
