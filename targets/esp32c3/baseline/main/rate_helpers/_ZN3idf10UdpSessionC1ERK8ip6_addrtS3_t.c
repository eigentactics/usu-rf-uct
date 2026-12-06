/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *copy_address(void *, const void *, size_t) __asm__("memcpy");
extern uint32_t _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t _ZN3idf10UdpSessionC1ERK8ip6_addrtS3_t(
    uint32_t self, uint32_t source_addr, uint32_t source_port,
    uint32_t destination_addr, uint32_t destination_port)
{
    unsigned char *session = (unsigned char *)(uintptr_t)self;

    copy_address(session, (const void *)(uintptr_t)source_addr, 20);
    *(alias_u16 *)(session + 20) = (uint16_t)source_port;

    uint32_t ipv4 =
        _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(destination_addr);

    *(alias_u32 *)(session + 24) = ipv4;
    *(alias_u16 *)(session + 28) = (uint16_t)destination_port;
    *(alias_u32 *)(session + 36) = 0;
    *(alias_u32 *)(session + 40) = 0;
    *(alias_u32 *)(session + 44) = 0;

    return ipv4;
}
