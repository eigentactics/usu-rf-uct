/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t ip_data[];

extern void *pbuf_alloc(int layer, uint16_t length, int type);
extern uint8_t pbuf_free(void *p);
extern uint8_t pbuf_remove_header(void *p, size_t length);
extern uint8_t pbuf_add_header(void *p, size_t length);
extern uint16_t pbuf_copy_partial(const void *p, void *dst,
                                  uint16_t length, uint16_t offset);

extern uint32_t lwip_htonl(uint32_t value);
extern uint16_t lwip_htons(uint16_t value);
extern uint16_t ip6_chksum_pseudo(void *p, uint8_t protocol, uint16_t length,
                                 const void *src, const void *dst);
extern void *nat64_netif_get(void);

extern void _ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr(
    void *result, const void *ipv4);
extern void _ZN3idf10UdpSession16OnSessionTimeoutEPv(void *arg);
extern void sys_untimeout(void (*handler)(void *), void *arg);
extern void sys_timeout(uint32_t delay, void (*handler)(void *), void *arg);

extern uint32_t esp_log_timestamp(void);

/* Capture the raw a0 left by the final log call on the error path. */
extern uint32_t log_call(int level, const char *tag, const char *format, ...)
    __asm__("esp_log");

/* Keep both copies as external calls. */
extern void *copy_call(void *dst, const void *src, size_t length)
    __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*netif_input_fn)(void *, void *);

static inline uint16_t load16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline void store16(void *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline void store32(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline uint16_t swap16(uint16_t value)
{
    return (uint16_t)((value << 8) | (value >> 8));
}

uint32_t _ZN3idf10UdpSession17OnDestUdpReceivedEP4pbuf(
    uint32_t session_addr, uint32_t received_addr)
{
    uint8_t *session = (uint8_t *)(uintptr_t)session_addr;
    uint8_t *received = (uint8_t *)(uintptr_t)received_addr;
    _Alignas(uint32_t) uint8_t translated_src[20];

    uint8_t *out = pbuf_alloc(14, (uint16_t)(load16(received + 8) + 48), 640);
    const uint8_t *ipv4_header =
        (const uint8_t *)(uintptr_t)load32(ip_data + 8);

    _ZN3idf27nat64_translate_to_ip6_addrERK8ip4_addr(
        translated_src, session + 24);
    sys_untimeout(_ZN3idf10UdpSession16OnSessionTimeoutEPv, session);
    sys_timeout(3600000, _ZN3idf10UdpSession16OnSessionTimeoutEPv, session);

    if (out == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        log_call(1, "NAT64", "E (%lu) %s: %s(%d): Failed to forward nat64 packet: cannot allocate\n", timestamp, "NAT64", "OnDestUdpReceived", 128);
        goto report_drop;
    }

    if (ipv4_header[8] <= 1) {
        uint32_t timestamp = esp_log_timestamp();
        log_call(1, "NAT64", "E (%lu) %s: %s(%d): Drop nat64 packet: ttl\n", timestamp, "NAT64", "OnDestUdpReceived", 130);
        goto free_and_report_drop;
    }

    uint32_t version_class = (uint32_t)(0x600u | ipv4_header[1]) << 20;
    uint8_t *packet = (uint8_t *)(uintptr_t)load32(out + 4);
    store32(packet, lwip_htonl(version_class));
    store16(packet + 4, lwip_htons((uint16_t)(load16(received + 8) + 8)));
    packet[6] = ipv4_header[9];
    packet[7] = (uint8_t)(ipv4_header[8] - 1);
    copy_call(packet + 8, translated_src, 16);
    copy_call(packet + 24, session, 16);

    pbuf_remove_header(out, 40);
    uint16_t source_port = load16(session + 28);
    uint16_t payload_length = load16(received + 8);
    store16(packet + 40, swap16(source_port));
    uint16_t destination_port = load16(session + 20);
    store16(packet + 46, 0);
    store16(packet + 42, swap16(destination_port));
    store16(packet + 44, swap16((uint16_t)(payload_length + 8)));
    pbuf_copy_partial(received, packet + 48, payload_length, 0);

    uint16_t checksum = ip6_chksum_pseudo(
        out, 17, load16(out + 8), translated_src, session);
    store16(packet + 46, checksum);
    pbuf_add_header(out, 40);

    const uint8_t *netif = nat64_netif_get();
    netif_input_fn input = (netif_input_fn)(uintptr_t)load32(netif + 472);
    void *input_netif = nat64_netif_get();
    if (input(out, input_netif) == 0)
        return 0;

free_and_report_drop:
    pbuf_free(out);

report_drop:
    return log_call(1, "NAT64", "E (%lu) %s: Failed to forward nat64 message\n", esp_log_timestamp(), "NAT64");
}
