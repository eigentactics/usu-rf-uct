/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef int8_t (*netif_input_fn)(void *, void *);
typedef netif_input_fn input_fn_alias __attribute__((__may_alias__));
typedef void (*timeout_fn)(void *);

extern void *pbuf_alloc(int, uint16_t, int);
extern uint8_t pbuf_remove_header(void *, size_t);
extern uint8_t pbuf_add_header(void *, size_t);
extern uint8_t pbuf_free(void *);
extern uint16_t lwip_htons(uint16_t);
extern uint32_t lwip_htonl(uint32_t);
extern void sys_untimeout(timeout_fn, void *);
extern void sys_timeout(uint32_t, timeout_fn, void *);
extern void _ZN3idf10TcpSession16OnSessionTimeoutEPv(void *);
extern void _ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr(void *,
                                                           const void *);
extern uint16_t ip6_chksum_pseudo(void *, uint8_t, uint16_t,
                                const void *, const void *);
extern void *nat64_netif_get(void);

/* Keep the three packet copies as calls to the external symbol. */
extern void *packet_memcpy(void *, const void *, size_t) __asm__("memcpy");

static uint16_t load16(const void *p)
{
    return *(const u16_alias *)p;
}

static uint32_t load32(const void *p)
{
    return *(const u32_alias *)p;
}

static void store16(void *p, uint16_t v)
{
    *(u16_alias *)p = v;
}

static void store32(void *p, uint32_t v)
{
    *(u32_alias *)p = v;
}

static uint16_t swap16(uint16_t v)
{
    return (uint16_t)(((uint32_t)v << 8) | (v >> 8));
}

uint32_t _ZN3idf10TcpSession9ForwardV4EPht(uint32_t session_addr,
                                         uint32_t packet_addr,
                                         uint32_t length)
{
    uint8_t *session = (uint8_t *)(uintptr_t)session_addr;
    const uint8_t *packet = (const uint8_t *)(uintptr_t)packet_addr;
    uint32_t source_ip6[6];

    if (load32(session + 36) == 0)
        return 259;
    if (length < 40)
        return 258;
    if (packet[8] <= 1)
        return 0;

    uint8_t *pbuf = pbuf_alloc(14, (uint16_t)(length + 20), 640);
    _ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr(source_ip6, session + 28);
    if (pbuf == NULL)
        return 257;

    uint16_t tcp_length = (uint16_t)(length - 20);
    sys_untimeout(_ZN3idf10TcpSession16OnSessionTimeoutEPv, session);

    uint16_t flags = lwip_htons(load16(packet + 32));
    if ((flags & 2) && load32(session + 36) == 1)
        store32(session + 36, 3);

    uint32_t timeout = 0x895440;
    if (flags & 4) {
        store32(session + 36, 2);
        timeout = 0x3a980;
    } else {
        uint32_t state = load32(session + 36);
        if (flags & 1) {
            if (state == 5) {
                store32(session + 36, 6);
                timeout = 0x3a980;
            } else {
                store32(session + 36, 4);
            }
        } else if (state == 2) {
            store32(session + 36, 3);
        }
    }
    sys_timeout(timeout, _ZN3idf10TcpSession16OnSessionTimeoutEPv, session);

    uint32_t traffic_class = packet[1];
    uint8_t *out = (uint8_t *)(uintptr_t)load32(pbuf + 4);
    store32(out, lwip_htonl((traffic_class | 0x600u) << 20));
    store16(out + 4, lwip_htons(tcp_length));
    out[6] = packet[9];
    out[7] = (uint8_t)(packet[8] - 1);

    const uint8_t *destination_ip6 = session + 4;
    packet_memcpy(out + 8, source_ip6, 16);
    packet_memcpy(out + 24, destination_ip6, 16);
    packet_memcpy(out + 40, packet + 20, tcp_length);

    store16(out + 40, swap16(load16(session + 34)));
    store16(out + 42, swap16(load16(session + 24)));

    pbuf_remove_header(pbuf, 40);
    uint16_t checksum_length = load16(pbuf + 8);
    store16(out + 56, 0);
    store16(out + 56, ip6_chksum_pseudo(pbuf, 6, checksum_length,
                                       source_ip6, destination_ip6));
    pbuf_add_header(pbuf, 40);

    const uint8_t *netif = nat64_netif_get();
    netif_input_fn input = *(const input_fn_alias *)(netif + 472);
    void *input_netif = nat64_netif_get();
    if (input(pbuf, input_netif) == 0)
        return 0;

    pbuf_free(pbuf);
    return UINT32_MAX;
}
