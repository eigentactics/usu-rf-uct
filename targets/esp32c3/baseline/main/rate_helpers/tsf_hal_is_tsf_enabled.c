/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_is_tsf_enabled(uint32_t index)
{
    if (index > 3u)
        return 0;
    return (int)(WIFI_MAC_REG32(WIFI_TSF_CFG_REG(index)) >> 31);
}
