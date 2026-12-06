/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t s_multicast_router_initialized[];
extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int32_t lwip_do_multicast_deinit(void *ctx);
extern int32_t esp_netif_tcpip_exec(int32_t (*fn)(void *), void *ctx);

uint32_t esp_openthread_multicast_router_deinit(void)
{
    s_multicast_router_initialized[0] = 0;
    esp_openthread_task_switching_lock_release();
    (void)esp_netif_tcpip_exec(lwip_do_multicast_deinit, NULL);
    return esp_openthread_task_switching_lock_acquire(UINT32_MAX);
}
