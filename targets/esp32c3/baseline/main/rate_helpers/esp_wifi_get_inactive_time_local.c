/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern uint8_t wifi_get_inactive_time_ic[] __asm__("g_ic");
extern uint8_t *wifi_get_inactive_time_nvs __asm__("g_wifi_nvs");
extern int wifi_init_completed(void);

int esp_wifi_get_inactive_time_local(void *arg)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (wifi_get_inactive_time_ic[
            offsetof(struct ieee80211com, init_state)] <= 1u)
        return 0x3002;

    const uint8_t *args = arg;
    uint32_t iface;
    memcpy(&iface,
           args + offsetof(struct wifi_inactive_time_args, interface),
           sizeof iface);
    if (iface > 2u)
        return 258;

    const uint8_t *nvs = wifi_get_inactive_time_nvs;
    uint16_t *out;
    memcpy(&out,
           args + offsetof(struct wifi_inactive_time_args, inactive_time),
           sizeof out);
    uint32_t mode = nvs[offsetof(struct wifi_nvs, opmode)];

    uint16_t value;
    if (iface == 0u) {
        if ((mode & 0xfdu) != 1u)
            return 258;
        memcpy(&value, nvs + offsetof(struct wifi_nvs, sta_ina_time),
               sizeof value);
    } else {
        if (iface != 1u || mode - 2u > 1u)
            return 258;
        memcpy(&value, nvs + offsetof(struct wifi_nvs, ap_ina_time),
               sizeof value);
    }

    *out = value;
    return 0;
}
