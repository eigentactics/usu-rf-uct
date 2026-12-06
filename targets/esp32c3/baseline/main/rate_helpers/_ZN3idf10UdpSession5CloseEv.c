/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct udp_pcb;

extern void _ZN3idf10UdpSession16OnSessionTimeoutEPv(void *);
extern void sys_untimeout(void (*handler)(void *), void *arg);
extern void udp_remove(struct udp_pcb *);
extern void _ZN3idf10UdpSessionD1Ev(void *);

/* Observe a0 after the sized delete, as the original tail call does. */
extern uint32_t sized_delete_a0(void *, unsigned int) __asm__("_ZdlPvj");

typedef struct udp_pcb *udp_pcb_slot __attribute__((__may_alias__));

uint32_t _ZN3idf10UdpSession5CloseEv(uint32_t self)
{
    void *session = (void *)(uintptr_t)self;

    sys_untimeout(_ZN3idf10UdpSession16OnSessionTimeoutEPv, session);

    struct udp_pcb *pcb = *(const udp_pcb_slot *)((unsigned char *)session + 36);
    if (pcb != 0)
        udp_remove(pcb);

    _ZN3idf10UdpSessionD1Ev(session);
    return sized_delete_a0(session, 48u);
}
