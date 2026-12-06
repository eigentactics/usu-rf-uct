/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_backbone_netif[];

typedef uint32_t alias_uint32_t __attribute__((__may_alias__));

uint32_t esp_openthread_set_backbone_netif(uint32_t netif)
{
    *(alias_uint32_t *)s_backbone_netif = netif;
    return netif;
}
