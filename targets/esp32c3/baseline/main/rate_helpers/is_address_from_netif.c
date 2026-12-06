/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* Bind to memcmp without letting the compiler replace the external call. */
extern int netif_memcmp(const void *, const void *, size_t) __asm__("memcmp");

uint32_t is_address_from_netif(uint32_t address, uint32_t netif)
{
    const unsigned char *iface = (const unsigned char *)(uintptr_t)netif;
    const void *addr = (const void *)(uintptr_t)address;

    if ((iface[527] & 1u) == 0)
        return 0;

    for (size_t i = 0; i < 12; ++i) {
        if ((iface[364 + i] & 0x10u) != 0 &&
            netif_memcmp(addr, iface + 76 + 24 * i, 16) == 0)
            return 1;
    }

    return 0;
}
