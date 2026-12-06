/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void esp_smartconfig_stop_local(void);
extern uint32_t esp_wifi_ipc_internal(void *request, uint32_t wait);

uint32_t esp_smartconfig_internal_stop(void)
{
    struct {
        void (*callback)(void);
        uint32_t word1;
        uint32_t word2;
    } request = {esp_smartconfig_stop_local, 0, 0};

    return esp_wifi_ipc_internal(&request, 1);
}
