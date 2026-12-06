/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_set_tbtt_soc_wakeup_disable(uint32_t index)
{
    if (index > 3u)
        return -1;

    WIFI_MAC_REG32(WIFI_TSF_CFG_REG(index)) &= ~WIFI_TSF_CFG_SOC_WAKEUP;
    return 0;
}
