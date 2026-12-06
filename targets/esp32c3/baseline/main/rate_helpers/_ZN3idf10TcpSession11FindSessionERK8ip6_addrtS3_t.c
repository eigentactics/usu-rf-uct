/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZN3idf10TcpSession14s_session_listE[];
extern _Bool _ZN3idf10TcpSession7MatchesERK8ip6_addrtS3_t(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t _ZN3idf10TcpSession11FindSessionERK8ip6_addrtS3_t(
    uint32_t addr1, uint32_t port1, uint32_t addr2, uint32_t port2)
{
    uint32_t session =
        *(const alias_u32 *)(const void *)_ZN3idf10TcpSession14s_session_listE;

    while (session != 0) {
        if (_ZN3idf10TcpSession7MatchesERK8ip6_addrtS3_t(
                session, addr1, port1, addr2, port2)) {
            return session;
        }

        session = *(const alias_u32 *)(uintptr_t)(session + 40u);
    }

    return 0;
}
