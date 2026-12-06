/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/nvs.h"

extern uint8_t *wifi_get_sta_inactive_time_nvs __asm__("g_wifi_nvs");

uint16_t ieee80211_get_nvs_sta_inactive_time(void)
{
    uint16_t inactive_time;
    memcpy(&inactive_time,
           wifi_get_sta_inactive_time_nvs +
               offsetof(struct wifi_nvs, sta_ina_time),
           sizeof inactive_time);
    return inactive_time;
}
