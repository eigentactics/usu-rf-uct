/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef struct {
    uint32_t (*function)(uint32_t);
    uint32_t argument;
    uint32_t reserved;
} smartconfig_ipc_request_t;

extern uint32_t esp_smartconfig_set_type_local(uint32_t);
extern uint32_t esp_wifi_ipc_internal(smartconfig_ipc_request_t *, uint32_t);

uint32_t esp_smartconfig_set_type(uint32_t type)
{
    smartconfig_ipc_request_t request = {
        esp_smartconfig_set_type_local,
        type,
        0u
    };

    return esp_wifi_ipc_internal(&request, 1u);
}
