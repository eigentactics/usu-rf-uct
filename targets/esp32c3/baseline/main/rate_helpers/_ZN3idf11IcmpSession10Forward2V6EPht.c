/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int8_t (*netif_input_fn)(void *, void *);

extern void *pbuf_alloc(int layer, uint16_t length, int type);
extern uint8_t pbuf_remove_header(void *p, size_t size);
extern uint8_t pbuf_add_header(void *p, size_t size);
extern uint8_t pbuf_free(void *p);
extern uint32_t lwip_htonl(uint32_t value);
extern uint16_t lwip_htons(uint16_t value);
extern uint16_t ip6_chksum_pseudo(void *p, uint8_t protocol, uint16_t length,
                                const void *source, const void *destination);
extern void *nat64_netif_get(void);
extern void _ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr(
    void *result, const void *ipv4);

/* Keep the three calls to the external memcpy symbol. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

uint32_t _ZN3idf11IcmpSession10Forward2V6EPht(uint32_t self,
                                           uint32_t packet,
                                           uint32_t length)
{
    const unsigned char *session = (const unsigned char *)(uintptr_t)self;
    const unsigned char *ipv4 = (const unsigned char *)(uintptr_t)packet;
    void *p = pbuf_alloc(14, (uint16_t)(length + 40u), 640);

    if (ipv4[20] != 0) {
        if (p != NULL)
            pbuf_free(p);
        return 0;
    }

    unsigned char *payload =
        (unsigned char *)(uintptr_t)*(const alias_u32 *)((unsigned char *)p + 4);
    uint32_t source[5];
    const unsigned char *destination = session + 4;

    copy_bytes(payload + 40, ipv4 + 20, length);
    *(alias_u32 *)(payload + 0) = lwip_htonl((0x600u | ipv4[1]) << 20);
    *(alias_u16 *)(payload + 4) = lwip_htons((uint16_t)length);
    payload[6] = 58;
    payload[7] = (unsigned char)(ipv4[8] - 1u);

    _ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr(source, session + 28);
    copy_bytes(payload + 8, source, 16);
    copy_bytes(payload + 24, destination, 16);

    payload[40] = 129;
    uint32_t identifier = *(const alias_u16 *)(session + 24);
    *(alias_u16 *)(payload + 44) =
        (uint16_t)((identifier << 8) | (identifier >> 8));
    uint16_t sequence = *(const alias_u16 *)(ipv4 + 26);
    *(alias_u16 *)(payload + 42) = 0;
    *(alias_u16 *)(payload + 46) = sequence;

    pbuf_remove_header(p, 40);
    uint16_t total_length = *(const alias_u16 *)((unsigned char *)p + 8);
    *(alias_u16 *)(payload + 42) =
        ip6_chksum_pseudo(p, 58, total_length, source, destination);
    pbuf_add_header(p, 40);

    const unsigned char *netif = nat64_netif_get();
    netif_input_fn input =
        (netif_input_fn)(uintptr_t)*(const alias_u32 *)(netif + 472);
    void *input_netif = nat64_netif_get();
    if (input(p, input_netif) != 0)
        pbuf_free(p);

    return 0;
}
