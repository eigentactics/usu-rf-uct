/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZL13s_nat64_netif[];

uint32_t nat64_netif_get(void)
{
    return (uint32_t)(uintptr_t)_ZL13s_nat64_netif;
}
