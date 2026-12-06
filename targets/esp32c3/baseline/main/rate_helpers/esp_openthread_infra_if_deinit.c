/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

typedef struct otInstance otInstance;

extern uint8_t _ZL9s_raw_pcb[];
extern int32_t _ZL18infra_if_do_deinitPv(void *arg);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *arg);
extern otInstance *esp_openthread_get_instance(void);
extern int otBorderRoutingSetEnabled(otInstance *instance, bool enabled);

uint32_t esp_openthread_infra_if_deinit(void)
{
    uint32_t raw_pcb;
    memcpy(&raw_pcb, _ZL9s_raw_pcb, sizeof raw_pcb);
    if (raw_pcb == 0) {
        return 259u;
    }

    esp_openthread_task_switching_lock_release();
    (void)esp_netif_tcpip_exec(_ZL18infra_if_do_deinitPv, NULL);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    otInstance *instance = esp_openthread_get_instance();
    return otBorderRoutingSetEnabled(instance, false) == 0 ? 0u : UINT32_MAX;
}
