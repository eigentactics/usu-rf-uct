/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void _ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery(
    uint32_t resolver, uint32_t query);
extern uint32_t esp_openthread_get_instance(void);
extern uint32_t otPlatDnsUpstreamQueryDone(
    uint32_t instance, uint32_t query, uint32_t response);

uint32_t _ZN8Resolver6CancelEP22otPlatDnsUpstreamQuery(
    uint32_t resolver, uint32_t query)
{
    _ZN8Resolver23FindAndCloseTransactionEP22otPlatDnsUpstreamQuery(
        resolver, query);
    uint32_t instance = esp_openthread_get_instance();
    return otPlatDnsUpstreamQueryDone(instance, query, 0);
}
