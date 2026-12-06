/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t _ZL10g_resolver[];
extern uint32_t _ZN8Resolver11UpdateFdSetEP33esp_openthread_mainloop_context_t(
    uint32_t resolver, uint32_t context);

uint32_t _ZL28dns_upstream_resolver_updateP33esp_openthread_mainloop_context_t(
    uint32_t context)
{
    uint32_t resolver;
    memcpy(&resolver, _ZL10g_resolver, sizeof resolver);

    if (resolver == 0)
        return 0;

    return _ZN8Resolver11UpdateFdSetEP33esp_openthread_mainloop_context_t(
        resolver, context);
}
