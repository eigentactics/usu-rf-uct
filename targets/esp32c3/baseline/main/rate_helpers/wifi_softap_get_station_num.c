/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

extern uint8_t wifi_softap_get_station_num_ic[] __asm__("g_ic");
extern uint8_t *wifi_softap_get_station_num_nvs __asm__("g_wifi_nvs");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

int wifi_softap_get_station_num(uint16_t *station_num)
{
    const volatile uint8_t *nvs = wifi_softap_get_station_num_nvs;
    unsigned mode = nvs[offsetof(struct wifi_nvs, opmode)];

    if (mode != 2u && mode != 3u)
        return 0x3005;

    uint32_t ap_addr = *(const volatile alias_u32 *)(
        wifi_softap_get_station_num_ic + offsetof(struct ieee80211com, ap_vif));

    if (station_num == 0)
        return 0x102;
    if (ap_addr == 0u)
        return 0x3007;

    unsigned limit = nvs[offsetof(struct wifi_nvs, ap_max_conn)];
    const volatile uint8_t *ap = (const volatile uint8_t *)(uintptr_t)ap_addr;
    volatile uint16_t *count = station_num;

    for (uint8_t i = 1; i <= limit; i = (uint8_t)(i + 1u)) {
        unsigned offset = NET80211_AP_NODE_SLOT_OFFSET(i);
        if (*(const volatile alias_u32 *)(ap + offset) != 0u)
            *count = (uint16_t)(*count + 1u);
    }

    return 0;
}
