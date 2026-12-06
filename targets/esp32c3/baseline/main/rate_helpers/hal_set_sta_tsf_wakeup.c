/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_set_sta_tsf_wakeup(uint32_t enable)
{
    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_CFG_REG(0));
    if (enable != 0u)
        value |= WIFI_TSF_CFG_SOC_WAKEUP;
    else
        value &= ~WIFI_TSF_CFG_SOC_WAKEUP;
    WIFI_MAC_REG32(WIFI_TSF_CFG_REG(0)) = value;
}
