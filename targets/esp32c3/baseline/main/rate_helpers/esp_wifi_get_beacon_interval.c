/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"

extern uint8_t wifi_get_beacon_interval_ic[] __asm__("g_ic");
extern int wifi_init_completed(void);
extern uint8_t *wifi_nvs_get(void);

int esp_wifi_get_beacon_interval(uint32_t *interval)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (wifi_get_beacon_interval_ic[
            offsetof(struct ieee80211com, init_state)] <= 1)
        return 0x3002;

    if (!interval)
        return 0x102;

    const uint8_t *nvs = wifi_nvs_get();
    if (!nvs)
        return 0x102;

    *interval =
        (uint32_t)nvs[offsetof(struct wifi_nvs, bcn_interval)] |
        ((uint32_t)nvs[offsetof(struct wifi_nvs, bcn_interval) + 1] << 8);
    return 0;
}
