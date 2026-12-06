/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

extern uint8_t _ZL18s_backbone_raw_pcb[];
extern uint8_t _ZL23s_backbone_icmp_raw_pcb[];

extern void nat64_get_prefix(void *);
extern uint16_t pbuf_copy_partial(const void *, void *, uint16_t, uint16_t);
extern uint8_t *skip_ipv6_header_and_extensions(uint8_t *, uint16_t, uint8_t *);

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

extern void *_ZN3idf10UdpSession10GetSessionERK8ip6_addrtS3_t(
    const void *, uint16_t, const void *, uint16_t);
extern void _ZN3idf10UdpSession4SendEPht(void *, uint8_t *, uint16_t);

extern void *_ZN3idf10TcpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtS5_t(
    void *, const void *, uint16_t, const void *, uint16_t);
extern void _ZN3idf10TcpSession9ForwardV6EPht(void *, uint8_t *, uint16_t);

extern uint32_t _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(const void *);
extern void *_ZN3idf11IcmpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtRK8ip4_addr(
    void *, const void *, uint16_t, const void *);
extern void _ZN3idf11IcmpSession10Forward2V4EPht(void *, uint8_t *, uint16_t);

/* Use a non-builtin C name to retain the external memcpy call. */
extern void *copy_ip6_bytes(void *, const void *, size_t) __asm__("memcpy");

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint16_t load_be16(const uint8_t *p)
{
    return (uint16_t)(((uint16_t)p[0] << 8) | (uint16_t)p[1]);
}

/* Retail: esp_log(1, .LC1 "NAT64", fmt, timestamp, .LC1, .LC9 "nat64_translate_ip6", line);
   fmt .LC10/.LC11/.LC12/.LC13/.LC14 for lines 105/115/130/135/140. */
static void log_error_at(int line)
{
    const char *fmt = line == 105 ? "E (%lu) %s: %s(%d): Invalid nat64 packet\n"
                    : line == 115 ? "E (%lu) %s: %s(%d): Failed to copy nat64 packet\n"
                    : line == 130 ? "E (%lu) %s: %s(%d): Invalid nat64 UDP packet\n"
                    : line == 135 ? "E (%lu) %s: %s(%d): Invalid nat64 TCP packet\n"
                    : "E (%lu) %s: %s(%d): Invalid nat64 ICMP packet\n";
    uint32_t timestamp = esp_log_timestamp();
    esp_log(1, "NAT64", fmt, timestamp, "NAT64", "nat64_translate_ip6", line);
}

uint32_t _ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr(
    uint32_t netif_arg, uint32_t pbuf_arg, uint32_t dest_arg)
{
    const uint8_t *pbuf = (const uint8_t *)(uintptr_t)pbuf_arg;
    const void *dest = (const void *)(uintptr_t)dest_arg;
    uint32_t prefix[6];
    uint32_t source[5];
    uint16_t total_len = load_le16(pbuf + 8);
    uint8_t *allocated = NULL;
    uint8_t *packet;
    uint8_t protocol;
    uint8_t *transport;
    uint16_t transport_len;
    void *session;

    (void)netif_arg;
    nat64_get_prefix(prefix);

    if (total_len <= 40) {
        log_error_at(105);
        return (uint32_t)-12;
    }

    if (memcmp(dest, prefix, ((const uint8_t *)prefix)[20] >> 3) != 0)
        return 0;

    if (load_le32(pbuf) != 0) {
        uint16_t copy_len = load_le16(pbuf + 8);
        allocated = malloc(copy_len);
        pbuf_copy_partial(pbuf, allocated, copy_len, 0);
        if (allocated == NULL) {
            log_error_at(115);
            return (uint32_t)-1;
        }
        packet = allocated;
    } else {
        packet = (uint8_t *)(uintptr_t)load_le32(pbuf + 4);
    }

    copy_ip6_bytes(source, packet + 8, 16);
    transport = skip_ipv6_header_and_extensions(packet, total_len, &protocol);
    if (packet[7] <= 1)
        goto done;

    transport_len = (uint16_t)((uint32_t)total_len -
                             ((uintptr_t)transport - (uintptr_t)packet));

    switch (protocol) {
    case 17:
        if (transport_len < 8) {
            log_error_at(130);
            break;
        }
        session = _ZN3idf10UdpSession10GetSessionERK8ip6_addrtS3_t(
            source, load_be16(transport), dest, load_be16(transport + 2));
        if (session != NULL)
            _ZN3idf10UdpSession4SendEPht(
                session, transport + 8, (uint16_t)(transport_len - 8));
        break;

    case 6:
        if (transport_len < 20) {
            log_error_at(135);
            break;
        }
        session = _ZN3idf10TcpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtS5_t(
            (void *)(uintptr_t)load_le32(_ZL18s_backbone_raw_pcb),
            source, load_be16(transport), dest, load_be16(transport + 2));
        if (session != NULL)
            _ZN3idf10TcpSession9ForwardV6EPht(session, transport, transport_len);
        break;

    case 58:
        if (transport_len < 8) {
            log_error_at(140);
            break;
        }
        if (transport[0] == 128) {
            uint16_t id = load_be16(transport + 4);
            void *pcb = (void *)(uintptr_t)load_le32(_ZL23s_backbone_icmp_raw_pcb);
            uint32_t ipv4 = _ZN3idf27nat64_get_embedded_ip4_addrERK8ip6_addr(dest);

            session = _ZN3idf11IcmpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtRK8ip4_addr(
                pcb, source, id, &ipv4);
            if (session != NULL)
                _ZN3idf11IcmpSession10Forward2V4EPht(session, transport, transport_len);
        }
        break;

    default: {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(2, "NAT64", "W (%lu) %s: nat64 packet type not supported yet\n\n", timestamp, "NAT64");
        break;
    }
    }

done:
    if (allocated != NULL)
        free(allocated);
    return (uint32_t)-12;
}
