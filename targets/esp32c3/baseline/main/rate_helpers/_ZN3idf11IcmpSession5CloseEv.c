/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void _ZN3idf11IcmpSession16OnSessionTimeoutEPv(void *);
extern void sys_untimeout(void (*handler)(void *), void *arg);
extern void _ZN3idf11IcmpSessionD1Ev(void *);

/* Capture the value left in a0 by the original tail call. */
extern uint32_t _ZdlPvj(void *, size_t);

uint32_t _ZN3idf11IcmpSession5CloseEv(uint32_t self)
{
    void *session = (void *)(uintptr_t)self;

    sys_untimeout(_ZN3idf11IcmpSession16OnSessionTimeoutEPv, session);
    _ZN3idf11IcmpSessionD1Ev(session);
    return _ZdlPvj(session, 44);
}
