/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void sc_smartconfig_restart_local(void);

struct sc_restart_request {
    void (*entry)(void);
    uint32_t argument;
    uint32_t reserved;
};

extern uint32_t esp_wifi_ipc_internal(struct sc_restart_request *, uint32_t);

uint32_t sc_smartconfig_restart(uint32_t argument)
{
    struct sc_restart_request request = {
        sc_smartconfig_restart_local,
        argument,
        0
    };

    return esp_wifi_ipc_internal(&request, 0);
}
