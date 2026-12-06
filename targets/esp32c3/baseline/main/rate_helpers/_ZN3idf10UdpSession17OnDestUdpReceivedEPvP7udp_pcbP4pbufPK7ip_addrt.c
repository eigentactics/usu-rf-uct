/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct pbuf;

extern void _ZN3idf10UdpSession17OnDestUdpReceivedEP4pbuf(
    void *session, struct pbuf *packet);
extern uint8_t pbuf_free(struct pbuf *packet);

uint32_t _ZN3idf10UdpSession17OnDestUdpReceivedEPvP7udp_pcbP4pbufPK7ip_addrt(
    uint32_t session, uint32_t pcb, uint32_t packet)
{
    struct pbuf *p = (struct pbuf *)(uintptr_t)packet;

    (void)pcb;
    _ZN3idf10UdpSession17OnDestUdpReceivedEP4pbuf(
        (void *)(uintptr_t)session, p);
    return (uint32_t)pbuf_free(p);
}
