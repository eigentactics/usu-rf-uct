/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZN3idf11IcmpSession19s_icmp_session_listE[];

extern uint32_t _ZN3idf11IcmpSession5MatchERK8ip6_addrtRK8ip4_addr(
    uint32_t session, uint32_t ip6, uint32_t id, uint32_t ip4);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t _ZN3idf11IcmpSession11FindSessionERK8ip6_addrtRK8ip4_addr(
    uint32_t ip6, uint32_t id, uint32_t ip4)
{
    uint32_t session = load_le32(_ZN3idf11IcmpSession19s_icmp_session_listE);

    while (session != 0) {
        if (_ZN3idf11IcmpSession5MatchERK8ip6_addrtRK8ip4_addr(
                session, ip6, id, ip4) != 0) {
            return session;
        }

        session = load_le32((const uint8_t *)(uintptr_t)session + 36);
    }

    return 0;
}
