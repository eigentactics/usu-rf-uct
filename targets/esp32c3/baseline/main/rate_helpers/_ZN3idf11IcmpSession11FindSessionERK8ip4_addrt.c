/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZN3idf11IcmpSession19s_icmp_session_listE[];
extern uint32_t _ZN3idf11IcmpSession5MatchERK8ip4_addrt(
    uint32_t session, uint32_t addr_ref, uint32_t id);

static uint32_t load_le32(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t _ZN3idf11IcmpSession11FindSessionERK8ip4_addrt(
    uint32_t addr_ref, uint32_t id)
{
    uint32_t session = load_le32(_ZN3idf11IcmpSession19s_icmp_session_listE);

    while (session != 0) {
        if (_ZN3idf11IcmpSession5MatchERK8ip4_addrt(session, addr_ref, id) != 0)
            return session;

        session = load_le32((const void *)((uintptr_t)session + 36u));
    }

    return 0;
}
