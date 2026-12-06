/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int esp_wifi_ipc_internal(void *, int);
extern int wifi_wps_start(void *);
extern int wifi_wps_stop(void *);

int wifi_set_wps_start_flag(uint8_t flag)
{
    struct {
        int (*callback)(void *);
        uint32_t reserved[2];
    } request = {
        .callback = flag ? wifi_wps_start : wifi_wps_stop,
        .reserved = {0, 0},
    };

    return esp_wifi_ipc_internal(&request, 1);
}
