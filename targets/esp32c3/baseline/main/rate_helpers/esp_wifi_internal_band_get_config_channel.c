/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/config.h"

extern int esp_wifi_ipc_internal(void *, int);
extern int esp_wifi_band_get_config_channel_local(void *);

int esp_wifi_internal_band_get_config_channel(uint32_t first, uint32_t second,
                                              void *third, void *fourth)
{
    struct wifi_band_config_channel_args args = {
        second, first, third, fourth
    };

    struct {
        void *fn;
        void *arg;
        uint32_t arg_size;
    } cfg = { (void *)esp_wifi_band_get_config_channel_local, &args, 0 };

    return esp_wifi_ipc_internal(&cfg, 1);
}
