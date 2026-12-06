/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct udp_pcb;
struct pbuf;

struct ip_addr {
    union {
        struct {
            uint32_t addr[4];
            uint8_t zone;
        } ip6;
        struct {
            uint32_t addr;
        } ip4;
    } u_addr;
    uint8_t type;
};

extern void sys_timeout(uint32_t, void (*)(void *), void *);
extern struct udp_pcb *udp_new(void);
extern int8_t udp_bind(struct udp_pcb *, const struct ip_addr *, uint16_t);
extern int8_t udp_connect(struct udp_pcb *, const struct ip_addr *, uint16_t);
extern void udp_recv(struct udp_pcb *,
                     void (*)(void *, struct udp_pcb *, struct pbuf *,
                              const struct ip_addr *, uint16_t),
                     void *);

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

extern void _ZN3idf10UdpSession16OnSessionTimeoutEPv(void *);
extern void _ZN3idf10UdpSession17OnDestUdpReceivedEPvP7udp_pcbP4pbufPK7ip_addrt(
    void *, struct udp_pcb *, struct pbuf *, const struct ip_addr *, uint16_t);
extern void _ZN3idf10UdpSession5CloseEv(void *);

uint32_t _ZN3idf10UdpSession4InitEt(uint32_t session, uint32_t port)
{
    unsigned char *self = (unsigned char *)(uintptr_t)session;
    struct udp_pcb **pcb_slot = (struct udp_pcb **)(self + 36);
    struct ip_addr destination;
    int line;

    sys_timeout(3600000u, _ZN3idf10UdpSession16OnSessionTimeoutEPv, self);

    struct udp_pcb *pcb = udp_new();
    *pcb_slot = pcb;
    if (pcb == 0) {
        line = 61;
    } else {
        if (udp_bind(pcb, 0, (uint16_t)port) == -8)
            (void)udp_bind(*pcb_slot, 0, 0);

        destination.u_addr.ip4.addr = *(const uint32_t *)(self + 24);
        destination.type = 0;
        if (udp_connect(*pcb_slot, &destination,
                        *(const uint16_t *)(self + 28)) == 0) {
            udp_recv(*pcb_slot,
                     _ZN3idf10UdpSession17OnDestUdpReceivedEPvP7udp_pcbP4pbufPK7ip_addrt,
                     self);
            return 0;
        }
        line = 73;
    }

    uint32_t timestamp = esp_log_timestamp();
    if (line == 61)
        esp_log(1, "NAT64", "E (%lu) %s: %s(%d): Failed to open udp pcb\n", timestamp, "NAT64", "Init", line);
    else
        esp_log(1, "NAT64", "E (%lu) %s: %s(%d): Failed to connect to nat64 src\n", timestamp, "NAT64", "Init",
                line);
    _ZN3idf10UdpSession5CloseEv(self);
    return UINT32_MAX;
}
