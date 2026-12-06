/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/config.h"

extern int esp_wifi_get_config_channel_local(void *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_internal_get_config_channel(uint32_t selector, void *out1, void *out2)
{
    struct wifi_config_channel_args args;

    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg;

    args.interface = selector;
    args.reserved_4 = 0;
    args.reserved_8 = 0;
    args.primary = out1;
    args.secondary = out2;

    cfg.fn = esp_wifi_get_config_channel_local;
    cfg.arg = &args;
    cfg.arg_size = 0;

    return esp_wifi_ipc_internal(&cfg, 1);
}
