/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct TcpSession;

extern struct TcpSession *_ZN3idf10TcpSession14s_session_listE;
extern void _ZN3idf10TcpSession5CloseEv(struct TcpSession *session);

uint32_t _ZN3idf10TcpSession23remove_all_tcp_sessionsEv(void)
{
    struct TcpSession *session;

    while ((session = _ZN3idf10TcpSession14s_session_listE) != 0)
        _ZN3idf10TcpSession5CloseEv(session);

    return 0;
}
