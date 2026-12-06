/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct pbuf;
struct udp_pcb;
struct netif;
struct esp_netif;

struct send_ip_addr {
    uint32_t addr[4];
    uint8_t zone;
    uint8_t padding[3];
    uint8_t type;
};

extern struct pbuf *pbuf_alloc(int layer, uint16_t length, int type);
extern int8_t pbuf_take_at(struct pbuf *p, const void *data,
                           uint16_t length, uint16_t offset);
extern uint8_t pbuf_free(struct pbuf *p);

extern struct esp_netif *esp_openthread_get_backbone_netif(void);
extern struct netif *to_underlying_lwip_netif(struct esp_netif *netif);
extern int8_t udp_sendto_if_src(struct udp_pcb *pcb, struct pbuf *p,
                               const struct send_ip_addr *dst, uint16_t port,
                               struct netif *netif, const void *src);

extern void _ZN3idf10UdpSession16OnSessionTimeoutEPv(void *);
extern void sys_untimeout(void (*handler)(void *), void *arg);
extern void sys_timeout(uint32_t ms, void (*handler)(void *), void *arg);

static uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)load_le16(p) | ((uint32_t)load_le16(p + 2) << 16);
}

uint32_t _ZN3idf10UdpSession4SendEPht(uint32_t session, uint32_t data,
                                    uint32_t length)
{
    unsigned char *self = (unsigned char *)(uintptr_t)session;
    struct pbuf *p = pbuf_alloc(74, (uint16_t)length, 640);

    struct send_ip_addr dst;
    dst.addr[0] = load_le32(self + 24);
    dst.type = 0;

    struct netif *netif =
        to_underlying_lwip_netif(esp_openthread_get_backbone_netif());
    const void *src = netif ? (const unsigned char *)netif + 4 : 0;

    sys_untimeout(_ZN3idf10UdpSession16OnSessionTimeoutEPv, self);
    sys_timeout(3600000, _ZN3idf10UdpSession16OnSessionTimeoutEPv, self);

    (void)pbuf_take_at(p, (const void *)(uintptr_t)data, (uint16_t)length, 0);
    if (!p)
        return 0;

    uint16_t port = load_le16(self + 28);
    struct udp_pcb *pcb = (struct udp_pcb *)(uintptr_t)load_le32(self + 36);
    int8_t result = udp_sendto_if_src(pcb, p, &dst, port, netif, src);
    (void)pbuf_free(p);

    return result == 0 ? length : 0;
}
