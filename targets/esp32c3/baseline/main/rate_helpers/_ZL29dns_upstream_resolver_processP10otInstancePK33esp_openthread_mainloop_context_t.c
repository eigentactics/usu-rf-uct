/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct Resolver;
struct esp_openthread_mainloop_context_t;

extern struct Resolver *_ZL10g_resolver;

extern void _ZN8Resolver7ProcessEPK33esp_openthread_mainloop_context_t(
    struct Resolver *resolver,
    const struct esp_openthread_mainloop_context_t *context);

/* The RV32 entry point receives the context in a1 and ignores a0. */
uint32_t _ZL29dns_upstream_resolver_processP10otInstancePK33esp_openthread_mainloop_context_t(
    void *instance,
    const struct esp_openthread_mainloop_context_t *context)
{
    (void)instance;

    struct Resolver *resolver = _ZL10g_resolver;
    if (resolver == 0)
        return 259u;

    _ZN8Resolver7ProcessEPK33esp_openthread_mainloop_context_t(resolver, context);

    return _ZL10g_resolver != 0 ? 0u : 259u;
}
