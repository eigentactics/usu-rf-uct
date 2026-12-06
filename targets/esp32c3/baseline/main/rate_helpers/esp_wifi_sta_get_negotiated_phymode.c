/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int esp_wifi_sta_get_negotiated_phymode_local(void *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_sta_get_negotiated_phymode(void *phymode)
{
    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg = {
        esp_wifi_sta_get_negotiated_phymode_local,
        phymode,
        0
    };

    return esp_wifi_ipc_internal(&cfg, 1);
}
