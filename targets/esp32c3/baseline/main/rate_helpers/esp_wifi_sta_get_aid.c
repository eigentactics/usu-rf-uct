/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int esp_wifi_ipc_internal(void *, int);
extern int esp_wifi_sta_get_aid_local(uint16_t *);

int esp_wifi_sta_get_aid(uint16_t *aid)
{
    struct {
        void *fn;
        void *arg;
        uint32_t arg_size;
    } cfg = {
        (void *)esp_wifi_sta_get_aid_local,
        aid,
        0
    };

    return esp_wifi_ipc_internal(&cfg, 1);
}
