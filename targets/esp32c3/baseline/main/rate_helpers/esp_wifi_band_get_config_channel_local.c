/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/config.h"
#include "net80211/nvs.h"

extern uint8_t *wifi_band_get_config_channel_nvs __asm__("g_wifi_nvs");

int esp_wifi_band_get_config_channel_local(void *arg)
{
    const uint8_t *args = arg;
    uint32_t band;
    uint32_t selector;
    uint8_t *primary;
    uint8_t *secondary;

    memcpy(&band,
           args + offsetof(struct wifi_band_config_channel_args, band),
           sizeof band);
    if (band > 2u)
        return 258;

    memcpy(&primary,
           args + offsetof(struct wifi_band_config_channel_args, primary),
           sizeof primary);
    if (primary == NULL)
        return 258;

    memcpy(&secondary,
           args + offsetof(struct wifi_band_config_channel_args, secondary),
           sizeof secondary);
    if (secondary == NULL)
        return 258;

    uint8_t *volatile *nvs_slot = &wifi_band_get_config_channel_nvs;
    const uint8_t *nvs = *nvs_slot;
    memcpy(&selector,
           args + offsetof(struct wifi_band_config_channel_args, interface),
           sizeof selector);
    const uint8_t mode = nvs[offsetof(struct wifi_nvs, opmode)];

    if (band == 0u) {
        if ((mode & 0xfdu) == 1u) {
            *primary = nvs[offsetof(struct wifi_nvs, sta_chan)];
            *secondary = 0;
        }
    } else if (band == 1u && (mode == 2u || mode == 3u)) {
        *primary = nvs[selector == 1u
                           ? offsetof(struct wifi_nvs, ap_chan)
                           : offsetof(struct wifi_nvs, ap_chan5g)];
        nvs = *nvs_slot;
        *secondary = nvs[selector == 1u
                             ? offsetof(struct wifi_nvs, ap_sndchan)
                             : offsetof(struct wifi_nvs, ap_sndchan5g)];
    }

    return 0;
}
