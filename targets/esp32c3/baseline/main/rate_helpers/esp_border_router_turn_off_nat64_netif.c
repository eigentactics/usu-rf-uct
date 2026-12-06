/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks_to_wait);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *ctx);

/* The original object defines this callback locally; expose it for linking
 * this translation unit separately. */
extern int32_t _ZL20turn_off_nat64_netifPv(void *ctx);

uint32_t esp_border_router_turn_off_nat64_netif(void)
{
    esp_openthread_task_switching_lock_release();
    (void)esp_netif_tcpip_exec(_ZL20turn_off_nat64_netifPv, NULL);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    return 0;
}
