/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZL10g_resolver[];

struct Resolver;
struct otPlatDnsUpstreamQuery;

extern uint32_t _ZN8Resolver6CancelEP22otPlatDnsUpstreamQuery(
    struct Resolver *, struct otPlatDnsUpstreamQuery *);

typedef uintptr_t resolver_word_t __attribute__((__may_alias__));

uint32_t otPlatDnsCancelUpstreamQuery(void)
{
    /* The original forwards the incoming a1 unchanged as the query. */
    register struct otPlatDnsUpstreamQuery *query __asm__("a1");
    __asm__ volatile ("" : "=r"(query) : : "memory");

    uintptr_t resolver = *(const resolver_word_t *)_ZL10g_resolver;
    if (resolver == 0)
        return 0;

    return _ZN8Resolver6CancelEP22otPlatDnsUpstreamQuery(
        (struct Resolver *)resolver, query);
}
