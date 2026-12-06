/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t timeout);
extern int32_t _ZL20dhcp6_pd_listen_taskPv(void *context);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *context);

struct dhcp6_pd_listen_args {
    uint8_t enabled;
    uint32_t infra_if_index;
};

_Static_assert(offsetof(struct dhcp6_pd_listen_args, infra_if_index) == 4,
               "Unexpected callback argument layout");

uint32_t otPlatInfraIfDhcp6PdClientSetListeningEnabled(
    uint32_t instance, uint32_t enabled, uint32_t infra_if_index)
{
    struct dhcp6_pd_listen_args args;

    (void)instance;
    args.infra_if_index = infra_if_index;
    args.enabled = (uint8_t)enabled;

    esp_openthread_task_switching_lock_release();
    (void)esp_netif_tcpip_exec(_ZL20dhcp6_pd_listen_taskPv, &args);
    return esp_openthread_task_switching_lock_acquire(UINT32_MAX);
}
