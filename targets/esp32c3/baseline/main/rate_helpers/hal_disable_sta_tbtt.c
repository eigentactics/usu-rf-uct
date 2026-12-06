/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_disable_sta_tbtt(void)
{
    WIFI_MAC_REG32(WIFI_TSF_CFG_REG(0)) &= ~WIFI_TSF_CFG_TBTT_ENABLE;
    WIFI_MAC_REG32(WIFI_TSF_INT_ENA_REG) &= ~WIFI_TSF_INT_TBTT(0);
}
