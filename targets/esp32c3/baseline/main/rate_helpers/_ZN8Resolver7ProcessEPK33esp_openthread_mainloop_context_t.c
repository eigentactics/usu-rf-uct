/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void _ZN8Resolver15ForwardResponseEPNS_11TransactionE(uint32_t, uint32_t);
extern void _ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery(
    uint32_t, uint32_t);

typedef uint32_t resolver_word __attribute__((__may_alias__));

static inline uint32_t resolver_load_word(uint32_t address)
{
    return *(const volatile resolver_word *)(uintptr_t)address;
}

uint32_t _ZN8Resolver7ProcessEPK33esp_openthread_mainloop_context_t(
    uint32_t resolver, uint32_t context)
{
    for (uint32_t i = 0; i < resolver_load_word(resolver + 4u); ++i) {
        uint32_t offset = i << 3;
        uint32_t transaction = resolver_load_word(resolver) + offset;

        if (resolver_load_word(transaction) == 0u)
            continue;

        uint32_t fd = resolver_load_word(transaction + 4u);
        if (fd > 63u)
            continue;

        uint32_t set_word = context + ((fd >> 5) << 2);
        uint32_t mask = UINT32_C(1) << (fd & 31u);

        if ((resolver_load_word(set_word + 16u) & mask) == 0u &&
            (resolver_load_word(set_word) & mask) == 0u)
            continue;

        _ZN8Resolver15ForwardResponseEPNS_11TransactionE(resolver, transaction);

        uint32_t current = resolver_load_word(resolver) + offset;
        uint32_t query = resolver_load_word(current);
        _ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery(
            resolver, query);
    }

    return resolver;
}
