/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void tsf_hal_set_modem_wakeup_early_time(uint32_t early_time)
{
    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG);
    WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG) =
        (value & ~WIFI_TSF_WAKEUP_EARLY_TIME_MASK) |
        (early_time & WIFI_TSF_WAKEUP_EARLY_TIME_MASK);
}
