/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void sc_channel_timer_cb_local(void *);

struct sc_channel_ipc_request {
    void (*callback)(void *);
    void *argument;
    uint32_t reserved;
};

extern uint32_t esp_wifi_ipc_internal(struct sc_channel_ipc_request *, uint32_t);

uint32_t sc_channel_timer_cb(uint32_t argument)
{
    struct sc_channel_ipc_request request = {
        sc_channel_timer_cb_local,
        (void *)(uintptr_t)argument,
        0
    };

    return esp_wifi_ipc_internal(&request, 0);
}
