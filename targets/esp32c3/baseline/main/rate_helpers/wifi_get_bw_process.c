/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/nvs.h"

int wifi_get_bw_process(void *arg)
{
    const uint8_t *request = arg;
    uint8_t iface = request[8];
    uintptr_t out_addr;
    memcpy(&out_addr, request + 12, sizeof out_addr);
    if (out_addr != 0) {
        uint32_t bandwidth = iface == 1 ? g_wifi_nvs->ap_phybw : g_wifi_nvs->sta_phybw;
        memcpy((void *)out_addr, &bandwidth, sizeof bandwidth);
    }
    return 0;
}
