/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/config.h"

extern int esp_wifi_get_negotiated_bw_local(void *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_internal_get_negotiated_bandwidth(uint32_t interface,
                                               uint8_t selector,
                                               void *output)
{
    struct wifi_negotiated_bandwidth_args args = {
        interface, selector, output, 0, 0
    };

    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg = {esp_wifi_get_negotiated_bw_local, &args, 0};

    return esp_wifi_ipc_internal(&cfg, 1);
}
