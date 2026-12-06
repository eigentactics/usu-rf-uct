/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t _ZN3idf10UdpSessionC2ERK8ip6_addrtS3_t(
    uint32_t self, uint32_t src_ip6, uint32_t src_port,
    uint32_t dst_ip6, uint32_t dst_port)
{
    unsigned char *session = (unsigned char *)(uintptr_t)self;

    memcpy(session, (const void *)(uintptr_t)src_ip6, 20);
    *(alias_u16 *)(session + 20) = (uint16_t)src_port;

    uint32_t dst_ip4 =
        _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(dst_ip6);

    *(alias_u32 *)(session + 24) = dst_ip4;
    *(alias_u16 *)(session + 28) = (uint16_t)dst_port;
    *(alias_u32 *)(session + 36) = 0;
    *(alias_u32 *)(session + 40) = 0;
    *(alias_u32 *)(session + 44) = 0;

    return dst_ip4;
}
