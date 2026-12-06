/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int esp_netif_ip6_get_addr_type(const void *);

uint32_t _ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s(uint32_t address)
{
    uint8_t count = 0;

    while (address != 0) {
        const unsigned char *node = (const unsigned char *)(uintptr_t)address;

        if (node[20] == 6 && esp_netif_ip6_get_addr_type(node) != 2)
            count = (uint8_t)(count + 1u);

        address = (uint32_t)node[24]
                | ((uint32_t)node[25] << 8)
                | ((uint32_t)node[26] << 16)
                | ((uint32_t)node[27] << 24);
    }

    return count;
}
