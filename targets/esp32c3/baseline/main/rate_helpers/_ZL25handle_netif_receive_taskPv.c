/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdlib.h>

extern uint8_t _ZL7s_netif[];

extern void *esp_openthread_get_instance(void);
extern void otPlatInfraIfRecvIcmp6Nd(void *instance, uint32_t if_index,
                                    const void *address, const uint8_t *packet,
                                    uint16_t length);

/* The original tail-calls free, leaving its outgoing a0 as the result. */
extern uint32_t free_result_register(void *) __asm__("free");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t _ZL25handle_netif_receive_taskPv(uint32_t arg)
{
    uint8_t *const task = (uint8_t *)(uintptr_t)arg;
    void *const instance = esp_openthread_get_instance();
    const uint8_t *const netif =
        (const uint8_t *)(uintptr_t)*(const alias_u32 *)_ZL7s_netif;
    const uint16_t length = *(const alias_u16 *)(task + 24);
    const uint8_t *const packet =
        (const uint8_t *)(uintptr_t)*(const alias_u32 *)(task + 20);
    const uint8_t if_index = (uint8_t)(netif[530] + 1u);

    otPlatInfraIfRecvIcmp6Nd(instance, if_index, task, packet, length);
    free((void *)(uintptr_t)*(const alias_u32 *)(task + 20));
    return free_result_register(task);
}
