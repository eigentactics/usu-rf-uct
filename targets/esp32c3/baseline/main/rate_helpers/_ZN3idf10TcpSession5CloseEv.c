/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void _ZN3idf10TcpSession16OnSessionTimeoutEPv(void *);
extern void sys_untimeout(void (*handler)(void *), void *arg);
extern void _ZN3idf10TcpSessionD1Ev(void *);
extern uint32_t _ZdlPvj(void *, unsigned int);

uint32_t _ZN3idf10TcpSession5CloseEv(uint32_t self)
{
    void *session = (void *)(uintptr_t)self;

    sys_untimeout(_ZN3idf10TcpSession16OnSessionTimeoutEPv, session);
    _ZN3idf10TcpSessionD1Ev(session);
    return _ZdlPvj(session, 48u);
}
