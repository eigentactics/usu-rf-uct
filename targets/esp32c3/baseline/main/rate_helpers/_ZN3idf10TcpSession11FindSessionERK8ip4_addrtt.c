/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZN3idf10TcpSession14s_session_listE[];
extern uint32_t _ZN3idf10TcpSession7MatchesERK8ip4_addrtt(
    uint32_t session, uint32_t addr_ref, uint32_t port1, uint32_t port2);

static uint32_t load_word(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t _ZN3idf10TcpSession11FindSessionERK8ip4_addrtt(
    uint32_t addr_ref, uint32_t port1, uint32_t port2)
{
    uint32_t session = load_word(_ZN3idf10TcpSession14s_session_listE);

    while (session != 0) {
        if (_ZN3idf10TcpSession7MatchesERK8ip4_addrtt(
                session, addr_ref, port1, port2) != 0) {
            return session;
        }

        session = load_word((const void *)((uintptr_t)session + 40u));
    }

    return 0;
}
