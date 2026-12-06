/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

extern uint8_t _ZL13s_nat64_netif[];
extern uint8_t _ZL25s_nat64_netif_initialized[];

extern int32_t _ZL18nat64_rebind_netifPv(void *);
extern int32_t _ZL19nat64_netif_do_initPv(void *);

extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *ctx);

uint32_t nat64_netif_init(void)
{
    int32_t (*callback)(void *);

    if (_ZL25s_nat64_netif_initialized[0] != 0 &&
        (_ZL13s_nat64_netif[527] & 1u) == 0) {
        callback = _ZL18nat64_rebind_netifPv;
    } else {
        memset(_ZL13s_nat64_netif, 0, 560);
        callback = _ZL19nat64_netif_do_initPv;
    }

    esp_openthread_task_switching_lock_release();
    int32_t result = esp_netif_tcpip_exec(callback, NULL);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    return (uint32_t)result;
}
