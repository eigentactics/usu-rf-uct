/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint8_t _ZL9s_raw_pcb[];
extern uint8_t _ZL7s_netif[];

typedef struct otInstance otInstance;

extern int32_t _ZL16infra_if_do_initPv(void *context);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *context);
extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern otInstance *esp_openthread_get_instance(void);
extern int otBorderRoutingInit(otInstance *instance, uint32_t if_index,
                               bool infra_if_running);
extern int otBorderRoutingSetEnabled(otInstance *instance, bool enabled);

typedef uint32_t alias_word __attribute__((__may_alias__));
typedef uint8_t *alias_netif_ptr __attribute__((__may_alias__));

uint32_t esp_openthread_infra_if_init(void)
{
    uint8_t *entry_netif;

    /* The pinned binary consumes the incoming a0 despite the void prototype. */
    __asm__ volatile ("mv %0, a0" : "=r" (entry_netif) : : "a0", "memory");

    if (*(const alias_word *)(const void *)_ZL9s_raw_pcb != 0)
        return 259u;

    if (entry_netif == 0)
        return 258u;

    alias_netif_ptr *netif_slot = (alias_netif_ptr *)(void *)_ZL7s_netif;
    *netif_slot = entry_netif;

    esp_openthread_task_switching_lock_release();
    uint32_t result =
        (uint32_t)esp_netif_tcpip_exec(_ZL16infra_if_do_initPv, 0);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    otInstance *instance = esp_openthread_get_instance();
    const uint8_t *netif = *netif_slot;
    uint32_t if_index = (uint8_t)(netif[530] + 1u);
    bool running = (netif[527] & 1u) != 0;

    if (otBorderRoutingInit(instance, if_index, running) != 0)
        return 259u;

    instance = esp_openthread_get_instance();
    if (otBorderRoutingSetEnabled(instance, true) != 0)
        return 259u;

    return result;
}
