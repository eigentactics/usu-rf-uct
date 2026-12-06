/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdlib.h>

extern uint32_t _ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s(uint32_t);
extern int esp_netif_ip6_get_addr_type(const void *);
extern void *copy_address_bytes(void *, const void *, size_t) __asm__("memcpy");

uint32_t _ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s(uint32_t head)
{
    uint32_t count = _ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s(head);
    uint32_t base = (uint32_t)(uintptr_t)calloc(count, 16);
    uint32_t index = 0;

    while (head != 0) {
        const unsigned char *node = (const unsigned char *)(uintptr_t)head;

        if (node[20] == 6 && esp_netif_ip6_get_addr_type(node) != 2) {
            uint32_t destination = base + (index << 4);
            copy_address_bytes((void *)(uintptr_t)destination, node, 16);
            ++index;
        }

        __builtin_memcpy(&head, node + 24, sizeof head);
    }

    return base;
}
