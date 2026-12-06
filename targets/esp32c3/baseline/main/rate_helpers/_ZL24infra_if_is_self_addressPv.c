/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZL7s_netif[] __attribute__((aligned(4)));
extern uint32_t is_address_from_netif(void *address, void *netif);

uint32_t _ZL24infra_if_is_self_addressPv(void)
{
    /* The original forwards incoming a0 despite the void prototype. */
    register void *address __asm__("a0");
    __asm__ volatile ("" : "=r"(address));

    void *netif;
    __builtin_memcpy(&netif, _ZL7s_netif, sizeof netif);

    return is_address_from_netif(address, netif) - UINT32_C(1);
}
