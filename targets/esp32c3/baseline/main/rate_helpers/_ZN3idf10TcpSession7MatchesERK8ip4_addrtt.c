/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const unsigned char *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

uint32_t _ZN3idf10TcpSession7MatchesERK8ip4_addrtt(
    uint32_t session, uint32_t address, uint32_t port1, uint32_t port2)
{
    const unsigned char *self = (const unsigned char *)(uintptr_t)session;
    const unsigned char *ip = (const unsigned char *)(uintptr_t)address;

    if (load_le32(self + 28) != load_le32(ip))
        return 0;
    if (load_le16(self + 34) != port1)
        return 0;
    return load_le16(self + 32) == port2;
}
