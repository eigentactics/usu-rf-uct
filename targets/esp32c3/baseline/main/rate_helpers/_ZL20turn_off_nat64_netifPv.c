/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct netif;

extern uint8_t _ZL13s_nat64_netif[];
extern void netif_set_down(struct netif *netif);

uint32_t _ZL20turn_off_nat64_netifPv(void)
{
    netif_set_down((struct netif *)_ZL13s_nat64_netif);
    return 0;
}
