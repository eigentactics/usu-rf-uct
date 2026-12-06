/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/config.h"
#include "net80211/nvs.h"

extern uint8_t *wifi_get_config_channel_nvs __asm__("g_wifi_nvs");

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

int esp_wifi_get_config_channel_local(void *arg)
{
    const unsigned char *cfg = arg;
    uint32_t iface = load_le32(
        cfg + offsetof(struct wifi_config_channel_args, interface));

    if (iface > 2u)
        return 258;

    uint8_t *primary = (uint8_t *)(uintptr_t)load_le32(
        cfg + offsetof(struct wifi_config_channel_args, primary));
    if (primary == 0)
        return 258;

    uint8_t *secondary = (uint8_t *)(uintptr_t)load_le32(
        cfg + offsetof(struct wifi_config_channel_args, secondary));
    if (secondary == 0)
        return 258;

    uint8_t *nvs = wifi_get_config_channel_nvs;
    uint8_t mode = nvs[offsetof(struct wifi_nvs, opmode)];

    if (iface == 0u) {
        if ((mode & 0xfdu) == 1u) {
            *primary = nvs[offsetof(struct wifi_nvs, sta_chan)];
            *secondary = 0;
        }
    } else if (iface == 1u && (mode == 2u || mode == 3u)) {
        *primary = nvs[offsetof(struct wifi_nvs, ap_chan)];
        *secondary =
            wifi_get_config_channel_nvs[offsetof(struct wifi_nvs, ap_sndchan)];
    }

    return 0;
}
