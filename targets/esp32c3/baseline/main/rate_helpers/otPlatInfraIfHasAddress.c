/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Preserve the external memcpy call even when built-in expansion is enabled. */
extern void *infra_if_memcpy(void *, const void *, size_t) __asm__("memcpy");

extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int esp_netif_tcpip_exec(int (*callback)(void *), void *context);

/* The original object-local callback must be made link-visible. */
extern int _ZL24infra_if_is_self_addressPv(void *);

uint32_t otPlatInfraIfHasAddress(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    _Alignas(uint32_t) unsigned char address[16];
    int result;

    (void)arg0;
    (void)arg1;

    infra_if_memcpy(address, (const void *)(uintptr_t)arg2, sizeof address);
    esp_openthread_task_switching_lock_release();
    result = esp_netif_tcpip_exec(_ZL24infra_if_is_self_addressPv, address);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    return (uint32_t)(result == 0);
}
