/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/config.h"

extern int esp_wifi_ipc_internal(void *, int);
extern int esp_wifi_ap_get_sta_aid_local(void *);

int esp_wifi_ap_get_sta_aid(const uint8_t *mac, uint16_t *aid)
{
    if (mac == 0 || aid == 0)
        return 258;

    struct wifi_ap_get_sta_aid_args args = { mac, aid };

    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg = { esp_wifi_ap_get_sta_aid_local, &args, 0 };

    return esp_wifi_ipc_internal(&cfg, 1);
}
