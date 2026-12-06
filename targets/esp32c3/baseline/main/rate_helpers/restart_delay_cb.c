/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void restart_delay_cb_local(uint32_t);
extern uint32_t esp_wifi_ipc_internal(void *, uint32_t);

uint32_t restart_delay_cb(uint32_t arg)
{
    struct {
        void (*callback)(uint32_t);
        uint32_t argument;
        uint32_t reserved;
    } request = { restart_delay_cb_local, arg, 0 };

    return esp_wifi_ipc_internal(&request, 0);
}
