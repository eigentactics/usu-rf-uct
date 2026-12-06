/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/config.h"

extern int esp_wifi_ipc_internal(void *, int);
extern int esp_wifi_get_negotiated_channel_local(void *);

int esp_wifi_internal_get_negotiated_channel(uint32_t interface_id,
                                             uint8_t selector,
                                             void *arg2,
                                             void *arg3)
{
    struct wifi_negotiated_channel_args args = {
        interface_id, selector, 0, arg2, arg3
    };

    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg = { esp_wifi_get_negotiated_channel_local, &args, 0 };

    return esp_wifi_ipc_internal(&cfg, 1);
}
