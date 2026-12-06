/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/config.h"
#include "net80211/nvs.h"

extern struct wifi_nvs *wifi_nvs_get(void);

int wifi_station_ap_check(int count)
{
    uintptr_t address = (uintptr_t)wifi_nvs_get()->sta_apinfo;
    uint32_t index = 0;

    while ((int32_t)index < count) {
        uint32_t value;
        memcpy(&value, (const void *)address, sizeof value);
        if (value + UINT32_C(1) > UINT32_C(1))
            return 1;

        address += 2u * sizeof(struct wifi_nvs_saved_ap);
        index += 2u;
    }

    return index != (uint32_t)count;
}
