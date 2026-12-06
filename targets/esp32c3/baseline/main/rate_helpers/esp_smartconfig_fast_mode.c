/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void esp_smartconfig_fast_mode_local(void);
extern uint32_t esp_wifi_ipc_internal(void *, uint32_t);

uint32_t esp_smartconfig_fast_mode(uint32_t mode)
{
    struct {
        void (*entry)(void);
        uint32_t argument;
        uint32_t reserved;
    } request = { esp_smartconfig_fast_mode_local, mode, 0 };

    return esp_wifi_ipc_internal(&request, 1);
}
