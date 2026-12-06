/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_disable_sta_tsf(void)
{
    WIFI_MAC_REG32(WIFI_TSF_CFG_REG(0)) &= ~WIFI_TSF_CFG_ENABLE_MASK;
}
