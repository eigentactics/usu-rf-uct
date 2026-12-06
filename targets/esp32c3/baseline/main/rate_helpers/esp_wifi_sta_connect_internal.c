/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/wifi_defs.h"

extern int wifi_init_completed(void);
extern int esp_wifi_ipc_internal(void *, uint32_t);
extern int wifi_sta_connect_internal_process(void *);

struct sta_connect_ipc_request {
    int (*process)(void *);
    const uint8_t *argument;
    uint32_t reserved;
};

_Static_assert(offsetof(struct sta_connect_ipc_request, argument) == 4,
               "Unexpected IPC argument offset");
_Static_assert(offsetof(struct sta_connect_ipc_request, reserved) == 8,
               "Unexpected IPC reserved field offset");
_Static_assert(sizeof(struct sta_connect_ipc_request) == 12,
               "Unexpected IPC request size");

int esp_wifi_sta_connect_internal(const uint8_t *argument)
{
    if (wifi_init_completed() == 0)
        return ESP_ERR_WIFI_NOT_INIT;

    if (argument == NULL)
        return ESP_ERR_INVALID_ARG;

    struct sta_connect_ipc_request request = {
        wifi_sta_connect_internal_process,
        argument,
        0
    };

    return esp_wifi_ipc_internal(&request, 1);
}
