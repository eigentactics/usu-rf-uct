/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t _ZL10g_resolver[];
extern void _ZN8Resolver6DeinitEv(void *self);
extern void _ZdlPvj(void *ptr, size_t size);
extern int32_t esp_openthread_platform_workflow_unregister(const char *name);

uint32_t esp_openthread_dns_upstream_resolver_deinit(void)
{
    void *resolver;
    memcpy(&resolver, _ZL10g_resolver, sizeof resolver);
    if (resolver == NULL) {
        return 0;
    }

    _ZN8Resolver6DeinitEv(resolver);

    memcpy(&resolver, _ZL10g_resolver, sizeof resolver);
    if (resolver != NULL) {
        _ZdlPvj(resolver, 8);
    }

    /* The disassembly does not show .LC18's contents; this name is inferred. */
    uint32_t result = (uint32_t)esp_openthread_platform_workflow_unregister(
        "dns_upstream_query");
    memset(_ZL10g_resolver, 0, sizeof resolver);
    return result;
}
