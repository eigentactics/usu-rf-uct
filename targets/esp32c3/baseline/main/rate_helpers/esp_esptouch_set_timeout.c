/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct esptouch_timeout_ipc_request {
    void (*callback)(void);
    uint32_t timeout;
    uint32_t reserved;
};

extern void esp_esptouch_set_timeout_local(void);
extern void esp_wifi_ipc_internal(void *request, uint32_t wait);

uint32_t esp_esptouch_set_timeout(uint32_t timeout)
{
    struct esptouch_timeout_ipc_request request = {
        esp_esptouch_set_timeout_local,
        timeout,
        0
    };

    esp_wifi_ipc_internal(&request, 1);
    return 0;
}
