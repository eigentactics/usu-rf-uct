/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *esp_openthread_get_instance(void);
extern void otPlatDnsUpstreamQueryDone(void *instance, void *query, void *response);
extern void _ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery(
    uint32_t resolver, void *query);

/* The original tail call leaves heap_caps_free's outgoing a0 as the result. */
extern uint32_t heap_caps_free(void *ptr);

typedef uint32_t resolver_word __attribute__((__may_alias__));

uint32_t _ZN8Resolver6DeinitEv(uint32_t self)
{
    const volatile resolver_word *resolver =
        (const volatile resolver_word *)(uintptr_t)self;

    for (uint32_t i = 0;; ++i) {
        uint32_t count = resolver[1];
        uint32_t base = resolver[0];

        if (i >= count)
            return heap_caps_free((void *)(uintptr_t)base);

        const volatile resolver_word *slot =
            (const volatile resolver_word *)(uintptr_t)(base + (i << 3));

        if (slot[0] == 0 || slot[1] == UINT32_MAX)
            continue;

        void *instance = esp_openthread_get_instance();
        otPlatDnsUpstreamQueryDone(instance, (void *)(uintptr_t)slot[0], 0);
        _ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery(
            self, (void *)(uintptr_t)slot[0]);
    }
}
