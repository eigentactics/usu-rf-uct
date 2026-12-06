/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pbuf_alloc(int layer, uint16_t length, int type);
extern int8_t pbuf_take(void *pbuf, const void *data, uint16_t length);
extern uint16_t inet_chksum_pbuf(void *pbuf);
extern void *esp_openthread_get_backbone_netif(void);
extern void *to_underlying_lwip_netif(void *netif);
extern const void *ip6_select_source_address(void *netif, const void *dest);
extern int8_t raw_sendto_if_src(void *pcb, void *pbuf, const void *dest,
                               void *netif, const void *src);
extern uint8_t pbuf_free(void *pbuf);

struct forward_ip_addr {
    uint32_t words[5];
    uint8_t type;
};

static uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_le16(unsigned char *p, uint16_t value)
{
    p[0] = (unsigned char)value;
    p[1] = (unsigned char)(value >> 8);
}

uint32_t _ZN3idf11IcmpSession10Forward2V4EPht(uint32_t session_addr,
                                            uint32_t input_addr,
                                            uint32_t length)
{
    const unsigned char *session = (const unsigned char *)(uintptr_t)session_addr;
    const unsigned char *input = (const unsigned char *)(uintptr_t)input_addr;
    void *packet = pbuf_alloc(54, (uint16_t)length, 640);
    (void)pbuf_take(packet, input, (uint16_t)length);

    uint8_t type = input[0];
    unsigned char *payload =
        (unsigned char *)(uintptr_t)load_le32((const unsigned char *)packet + 4);
    if (type == 128)
        payload[0] = 8;

    uint16_t id = load_le16(session + 32);
    store_le16(payload + 4, (uint16_t)((id << 8) | (id >> 8)));

    uint16_t sequence = load_le16(input + 6);
    store_le16(payload + 2, 0);
    store_le16(payload + 6, sequence);
    store_le16(payload + 2, inet_chksum_pbuf(packet));

    struct forward_ip_addr dest;
    dest.words[0] = load_le32(session + 28);
    dest.type = 0;

    void *netif = esp_openthread_get_backbone_netif();
    netif = to_underlying_lwip_netif(netif);

    const void *src = NULL;
    if (netif != NULL) {
        if (dest.type == 6)
            src = ip6_select_source_address(netif, &dest);
        else
            src = (const unsigned char *)netif + 4;
    }

    void *pcb = (void *)(uintptr_t)load_le32(session);
    (void)raw_sendto_if_src(pcb, packet, &dest, netif, src);
    (void)pbuf_free(packet);
    return 0;
}
