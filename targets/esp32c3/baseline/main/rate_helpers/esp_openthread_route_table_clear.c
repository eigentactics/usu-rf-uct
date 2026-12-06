/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int32_t route_table_remove_all_routes(void *context);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *context);

uint32_t esp_openthread_route_table_clear(void)
{
    esp_openthread_task_switching_lock_release();
    (void)esp_netif_tcpip_exec(route_table_remove_all_routes, NULL);
    return esp_openthread_task_switching_lock_acquire(UINT32_MAX);
}
