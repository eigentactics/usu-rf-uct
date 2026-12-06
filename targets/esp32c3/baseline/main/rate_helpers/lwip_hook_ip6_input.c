/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void esp_openthread_multicast_forward_packet(uint32_t pbuf,
                                                   uint32_t netif);
extern uint32_t esp_openthread_get_lwip_backbone_netif(void);
extern const uint8_t *skip_ipv6_header_and_extensions(const uint8_t *packet,
                                                       uint16_t length,
                                                       uint8_t *next_header);
extern void handle_mldv2_input(const uint8_t *packet, const uint8_t *icmp,
                               uint16_t length, uint32_t netif);
extern void send_mldv2_report_netif(uint32_t netif);
extern int esp_openthread_multicast_listener_add(const void *group,
                                                const void *source,
                                                uint32_t netif);
extern int esp_openthread_multicast_listener_remove(const void *group,
                                                   const void *source,
                                                   uint32_t netif);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

/* Keep the two copies as calls to the external memcpy symbol. */
extern void *hook_memcpy(void *, const void *, size_t) __asm__("memcpy");

struct hook_ip6_addr {
    uint32_t words[4];
    uint8_t zone;
};

static uint16_t hook_load_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t hook_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

uint32_t lwip_hook_ip6_input(uint32_t pbuf, uint32_t netif)
{
    const uint8_t *p = (const uint8_t *)(uintptr_t)pbuf;
    uint16_t len = hook_load_le16(p + 10);
    uint16_t total_len = hook_load_le16(p + 8);

    if (len != total_len || total_len < 40)
        return 0;

    const uint8_t *packet =
        (const uint8_t *)(uintptr_t)hook_load_le32(p + 4);
    uint32_t destination = hook_load_le32(packet + 24);

    if ((destination & 0xffu) != 0xffu)
        return 0;

    if ((destination & 0x8fffu) != 0x01ffu && packet[7] > 1)
        esp_openthread_multicast_forward_packet(pbuf, netif);

    if (esp_openthread_get_lwip_backbone_netif() != netif)
        return 0;

    uint8_t next_header;
    const uint8_t *icmp =
        skip_ipv6_header_and_extensions(packet, total_len, &next_header);

    if (icmp == NULL || next_header != 58)
        return 0;

    uint16_t remaining = (uint16_t)((uintptr_t)total_len -
                                  ((uintptr_t)icmp - (uintptr_t)packet));
    if (remaining < 8)
        return 0;

    uint8_t type = icmp[0];
    if (type == 131 || type == 132) {
        if (remaining < 24)
            return 0;

        struct hook_ip6_addr source;
        struct hook_ip6_addr group;

        hook_memcpy(source.words, packet + 8, 16);
        source.zone = 0;
        hook_memcpy(group.words, icmp + 8, 16);
        group.zone = 0;

        int result;
        if (type == 131)
            result = esp_openthread_multicast_listener_add(&group, &source,
                                                           netif);
        else
            result = esp_openthread_multicast_listener_remove(&group, &source,
                                                              netif);

        if (result != 0) {
            uint32_t timestamp = esp_log_timestamp();
            if (type == 131)
                esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to add backbone multicast listener\n",
                        timestamp, "OPENTHREAD");
            else
                esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to remove backbone multicast listener\n",
                        timestamp, "OPENTHREAD");
        }
    } else if (type == 143) {
        handle_mldv2_input(packet, icmp, remaining, netif);
    } else if (type == 130 && remaining >= 28) {
        send_mldv2_report_netif(netif);
    }

    return 0;
}
