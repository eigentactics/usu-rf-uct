/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

struct pbuf;
struct netif;
struct raw_pcb;
struct esp_netif;

struct ip_address {
    uint32_t words[5];
    uint8_t type;
    uint8_t padding[3];
};

extern struct pbuf *pbuf_alloc(int, uint16_t, int);
extern int8_t pbuf_take(struct pbuf *, const void *, uint16_t);
extern uint8_t pbuf_free(struct pbuf *);
extern uint16_t lwip_htons(uint16_t);
extern void sys_untimeout(void (*)(void *), void *);
extern void sys_timeout(uint32_t, void (*)(void *), void *);
extern void _ZN3idf10TcpSession16OnSessionTimeoutEPv(void *);
extern struct esp_netif *esp_openthread_get_backbone_netif(void);
extern struct netif *to_underlying_lwip_netif(struct esp_netif *);
extern const struct ip_address *ip6_select_source_address(
    struct netif *, const void *);
extern uint16_t ip_chksum_pseudo(struct pbuf *, uint8_t, uint16_t,
                                const struct ip_address *,
                                const struct ip_address *);
extern int8_t raw_sendto_if_src(struct raw_pcb *, struct pbuf *,
                               const struct ip_address *, struct netif *,
                               const struct ip_address *);

static uint16_t swap16(uint16_t value)
{
    return (uint16_t)((value << 8) | (value >> 8));
}

uint32_t _ZN3idf10TcpSession9ForwardV6EPht(uint32_t session_addr,
                                         uint32_t packet_addr,
                                         uint32_t length)
{
    if (length < 20u)
        return 258u;

    struct pbuf *p = pbuf_alloc(54, (uint16_t)length, 640);
    if (p == 0)
        return 257u;

    uint8_t *session = (uint8_t *)(uintptr_t)session_addr;
    const uint8_t *packet = (const uint8_t *)(uintptr_t)packet_addr;
    alias_u32 *state = (alias_u32 *)(session + 36);

    sys_untimeout(_ZN3idf10TcpSession16OnSessionTimeoutEPv, session);

    uint16_t flags = lwip_htons(*(const alias_u16 *)(packet + 12));
    if ((flags & 2u) != 0 && *state == 0)
        *state = 1;

    uint32_t timeout = 9000000u;
    if ((flags & 4u) != 0) {
        *state = 2;
        timeout = 240000u;
    } else if ((flags & 1u) != 0) {
        if (*state == 4) {
            *state = 6;
            timeout = 240000u;
        } else {
            *state = 5;
        }
    } else if (*state == 2) {
        *state = 3;
    }

    sys_timeout(timeout, _ZN3idf10TcpSession16OnSessionTimeoutEPv, session);

    if (*state != 0) {
        uint8_t *pbuf_bytes = (uint8_t *)p;
        struct ip_address destination;
        const struct ip_address *source = 0;

        (void)pbuf_take(p, packet, (uint16_t)length);

        uint16_t source_port = *(const alias_u16 *)(session + 32);
        uint8_t *payload =
            (uint8_t *)(uintptr_t)*(const alias_u32 *)(pbuf_bytes + 4);
        *(alias_u16 *)(payload + 0) = swap16(source_port);
        uint16_t destination_port = *(const alias_u16 *)(session + 34);
        *(alias_u16 *)(payload + 16) = 0;
        *(alias_u16 *)(payload + 2) = swap16(destination_port);

        destination.words[0] = *(const alias_u32 *)(session + 28);
        destination.type = 0;

        struct netif *netif =
            to_underlying_lwip_netif(esp_openthread_get_backbone_netif());

        if (netif != 0) {
            if (destination.type == 6)
                source = ip6_select_source_address(netif, &destination);
            else
                source = (const struct ip_address *)((const uint8_t *)netif + 4);
        }

        uint16_t total_length = *(const alias_u16 *)(pbuf_bytes + 8);
        uint16_t checksum =
            ip_chksum_pseudo(p, 6, total_length, source, &destination);
        *(alias_u16 *)(payload + 16) = checksum;

        struct raw_pcb *pcb =
            (struct raw_pcb *)(uintptr_t)*(const alias_u32 *)session;
        (void)raw_sendto_if_src(pcb, p, &destination, netif, source);
    }

    (void)pbuf_free(p);
    return 0u;
}
