/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct pbuf;
struct netif;

typedef struct {
    uint32_t words[4];
    uint8_t zone;
} ipv6_address;

typedef struct {
    ipv6_address prefix;
    uint8_t prefix_length;
    ipv6_address next_hop;
    int8_t preference;
    uint32_t lifetime;
    struct netif *netif;
} route_entry;

extern uint16_t pbuf_copy_partial(const struct pbuf *, void *,
                                  uint16_t, uint16_t);
extern uint32_t is_address_from_netif(const ipv6_address *, struct netif *);
extern uint32_t lwip_htonl(uint32_t);
extern char *ip6addr_ntoa(const ipv6_address *);
extern int32_t esp_openthread_route_table_add_route_entry(route_entry *);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

/* Keep the original memcpy calls even when their lengths are constant. */
extern void *external_memcpy(void *, const void *, size_t) __asm__("memcpy");

static uint16_t read_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

uint32_t icmp6_raw_recv_handler(uint32_t arg, uint32_t pcb, uint32_t pbuf,
                               uint32_t addr, uint32_t input_netif)
{
    (void)arg;
    (void)pcb;
    (void)addr;

    const char *tag = "OPENTHREAD"; /* Retail .LC0. */
    const uint8_t *pbuf_bytes = (const uint8_t *)(uintptr_t)pbuf;
    const uint8_t *ip = (const uint8_t *)(uintptr_t)read_le32(pbuf_bytes + 4);
    struct netif *netif = (struct netif *)(uintptr_t)input_netif;
    ipv6_address source;

    external_memcpy(&source, ip + 8, 16);

    uint32_t destination = read_le32(ip + 24);
    if ((uint8_t)destination == 0xff) {
        if (destination != 0x000002ffu ||
            read_le32(ip + 28) != 0 || read_le32(ip + 32) != 0)
            return UINT32_MAX;

        uint32_t tail = read_le32(ip + 36);
        if (tail != 0x01000000u && tail != 0x02000000u)
            return UINT32_MAX;
    }

    if (ip[7] != 255 || ip[6] != 58)
        return UINT32_MAX;

    uint16_t length = (uint16_t)(read_le16(pbuf_bytes + 8) - 40);
    uint8_t *icmp = malloc(length);
    if (icmp == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, tag, "E (%lu) %s: Failed to allocate icmp6 buffer\n", timestamp, tag); /* .LC2 */
        return UINT32_MAX;
    }

    pbuf_copy_partial((const struct pbuf *)(uintptr_t)pbuf, icmp, length, 40);

    uint8_t type = icmp[0];
    if (type != 133 && type != 134 && type != 136) {
        free(icmp);
        return UINT32_MAX;
    }

    if (type == 134) {
        uint16_t offset = 16;
        while (offset + 1 < length) {
            const uint8_t *option = icmp + offset;
            uint8_t option_length = (uint8_t)(option[1] * 8u);
            if (option_length == 0 || option_length > length) {
                uint32_t timestamp = esp_log_timestamp();
                esp_log(2, tag, "W (%lu) %s: Invalid RA packets, ignored\n", timestamp, tag); /* .LC3 */
                break;
            }

            if (option[0] == 24) {
                source.zone = 0;
                if (is_address_from_netif(&source, netif) == 0) {
                    uint8_t flags = option[3];
                    uint32_t timestamp = esp_log_timestamp();
                    esp_log(3, tag, "I (%lu) %s: Received RIO\n", timestamp, tag); /* .LC4 */

                    uint8_t prefix_length = option[2];
                    if ((uint8_t)(prefix_length - 1u) >= 128u) {
                        timestamp = esp_log_timestamp();
                        esp_log(2, tag, "W (%lu) %s: Invalid RIO prefix length, ignored\n", timestamp, tag); /* .LC5 */
                        break;
                    }

                    size_t prefix_bytes = prefix_length >> 3;
                    if (option_length >= 8u + prefix_bytes) {
                        uint32_t prefix[5] = {0, 0, 0, 0, 0};
                        route_entry route;

                        external_memcpy(prefix, option + 8, prefix_bytes);
                        route.netif = netif;
                        external_memcpy(&route.next_hop, &source, 20);
                        route.prefix_length = prefix_length;
                        external_memcpy(&route.prefix, prefix, 20);

                        uint32_t wire_lifetime = read_le32(option + 4);
                        route.preference = (int8_t)(((flags >> 3) & 1) -
                                                    ((flags & 0x10) ? 2 : 0));
                        route.lifetime = lwip_htonl(wire_lifetime);

                        timestamp = esp_log_timestamp();
                        const char *prefix_text =
                            ip6addr_ntoa((const ipv6_address *)(const void *)prefix);
                        esp_log(3, tag, "I (%lu) %s: prefix %s lifetime %lu\n\n", timestamp, tag, prefix_text, /* .LC6 */
                                route.lifetime);

                        if (esp_openthread_route_table_add_route_entry(&route) == 0) {
                            timestamp = esp_log_timestamp();
                            /* Retail logs .LC7 when the add returns 0 (bnez a0 skips it at 0x236). */
                            esp_log(3, tag, "I (%lu) %s: Failed to add route table entry\n\n", timestamp, tag);
                        }
                    }
                }
            }

            offset = (uint16_t)(offset + option_length);
        }
    }

    free(icmp);
    return 0;
}
