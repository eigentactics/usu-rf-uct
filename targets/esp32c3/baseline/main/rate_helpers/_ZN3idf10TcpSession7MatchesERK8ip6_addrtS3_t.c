/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int session_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern uint32_t _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(uint32_t);

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const unsigned char *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

uint32_t _ZN3idf10TcpSession7MatchesERK8ip6_addrtS3_t(
    uint32_t self, uint32_t addr1, uint32_t port1,
    uint32_t addr2, uint32_t port2)
{
    const unsigned char *session = (const unsigned char *)(uintptr_t)self;

    if (session_memcmp(session + 4, (const void *)(uintptr_t)addr1, 16) != 0)
        return 0;

    if (load_le16(session + 24) != port1)
        return 0;

    uint32_t stored_ip4 = load_le32(session + 28);
    uint32_t embedded_ip4 =
        _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(addr2);

    if (stored_ip4 != embedded_ip4)
        return 0;

    return load_le16(session + 34) == port2;
}
