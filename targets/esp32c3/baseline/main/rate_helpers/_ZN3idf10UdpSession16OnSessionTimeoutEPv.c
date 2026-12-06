/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t _ZN3idf10UdpSession5CloseEv(void *session);

uint32_t _ZN3idf10UdpSession16OnSessionTimeoutEPv(void)
{
    /* The callback argument arrives in a0 despite the supplied C prototype. */
    register void *session __asm__("a0");
    __asm__ volatile ("" : "=r"(session));
    return _ZN3idf10UdpSession5CloseEv(session);
}
