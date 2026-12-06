/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef struct {
    uint32_t (*callback)(uint32_t);
    uint32_t argument;
    uint32_t reserved;
} smartconfig_ipc_request_t;

extern uint32_t esp_smartconfig_start_local(uint32_t);
extern uint32_t esp_wifi_ipc_internal(smartconfig_ipc_request_t *, uint32_t);

uint32_t esp_smartconfig_internal_start(uint32_t argument)
{
    smartconfig_ipc_request_t request = {
        .callback = esp_smartconfig_start_local,
        .argument = argument,
        .reserved = 0
    };

    return esp_wifi_ipc_internal(&request, 1);
}
