/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_timer_update_by_rtc(uint32_t enable, uint32_t rtc_value)
{
    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG);
    if (enable != 0u) {
        WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG) = value | WIFI_TSF_WAKEUP_RTC_UPDATE;
        value = WIFI_MAC_REG32(WIFI_TSF_RTC_UPDATE_REG);
        WIFI_MAC_REG32(WIFI_TSF_RTC_UPDATE_REG) =
            (value & ~WIFI_TSF_RTC_UPDATE_MASK) | (rtc_value & WIFI_TSF_RTC_UPDATE_MASK);
    } else {
        WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG) = value & ~WIFI_TSF_WAKEUP_RTC_UPDATE;
    }
}
