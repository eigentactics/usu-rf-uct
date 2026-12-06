/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/config.h"

extern int wifi_init_completed(void);
extern int esp_wifi_get_inactive_time_local(void *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_get_inactive_time(uint32_t interface, uint16_t *inactive_time)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (!inactive_time)
        return 0x102;

    struct wifi_inactive_time_args args = { interface, inactive_time };

    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg = { esp_wifi_get_inactive_time_local, &args, 0 };

    return esp_wifi_ipc_internal(&cfg, 1);
}
