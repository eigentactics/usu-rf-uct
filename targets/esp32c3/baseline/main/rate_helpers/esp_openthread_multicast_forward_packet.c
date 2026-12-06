/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_multicast_forwarding_enabled[];
extern uint8_t s_netif_listener_lists[];
extern uint8_t s_udp_send_pcb[];
extern uint8_t s_icmp_send_pcb[];

extern uint32_t esp_openthread_get_backbone_netif(void);
extern uint32_t esp_netif_get_handle_from_ifkey(const char *);
extern uint32_t to_underlying_lwip_netif(uint32_t);
extern uint32_t skip_ipv6_header_and_extensions(const void *, uint16_t,
                                               uint8_t *);
extern uint32_t esp_openthread_mcast_filter(const void *, const void *,
                                           uint32_t, uint32_t);
extern uint32_t pbuf_alloc(uint32_t, uint16_t, uint32_t);
extern int8_t pbuf_take(uint32_t, const void *, uint16_t);
extern void raw_bind_netif(uint32_t, uint32_t);
extern int8_t raw_sendto_if_src(uint32_t, uint32_t, const void *, uint32_t,
                               const void *);
extern uint8_t pbuf_free(uint32_t);
extern uint32_t esp_log_timestamp(void);

/* The original returns the contents of a0 after the allocation-error log. */
extern uint32_t log_return_register(uint32_t, const char *, const char *, ...)
    __asm__("esp_log");

/* Use non-builtin names to retain the calls even for constant sizes. */
extern void *packet_copy(void *, const void *, size_t) __asm__("memcpy");
extern int packet_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline uint8_t *bytes_at(uint32_t address)
{
    return (uint8_t *)(uintptr_t)address;
}

static inline uint32_t load_word(const void *address)
{
    return *(const alias_u32 *)address;
}

static inline uint16_t load_halfword(const void *address)
{
    return *(const alias_u16 *)address;
}

uint32_t esp_openthread_multicast_forward_packet(uint32_t packet,
                                                uint32_t input_netif)
{
    uint32_t result;
    uint32_t output_netif;
    uint8_t protocol;
    _Alignas(4) uint8_t destination[24];
    _Alignas(4) uint8_t source[24];
    _Alignas(4) uint8_t filter_destination[24];
    _Alignas(4) uint8_t filter_source[24];
    /* The log tag and format strings are not present in the listing. */
    const char *const log_tag = "OPENTHREAD";

    if (__atomic_load_n(s_multicast_forwarding_enabled, __ATOMIC_SEQ_CST) == 0)
        return packet;

    result = to_underlying_lwip_netif(esp_openthread_get_backbone_netif());
    if (result != input_netif) {
        result = to_underlying_lwip_netif(
            esp_netif_get_handle_from_ifkey("OT_DEF"));
        if (result != input_netif)
            return result;
    }

    const uint8_t *ip6 = bytes_at(load_word(bytes_at(packet) + 4));
    uint16_t packet_length = load_halfword(bytes_at(packet) + 8);
    uint32_t transport =
        skip_ipv6_header_and_extensions(ip6, packet_length, &protocol);
    if (transport == 0 || protocol == 6)
        return transport;

    uint32_t destination_word = load_word(ip6 + 24);
    if ((destination_word & UINT32_C(0xff)) != UINT32_C(0xff))
        return transport;
    if ((((destination_word & UINT32_C(0x8fff)) - UINT32_C(0x1ff)) &
         ~UINT32_C(0x100)) == 0)
        return transport;

    uint32_t list = load_word(s_netif_listener_lists);
    destination[20] = 6;
    packet_copy(destination, ip6 + 24, 20);
    source[20] = 6;
    packet_copy(source, ip6 + 8, 20);

    while (list != 0) {
        const uint8_t *entry = bytes_at(list);
        output_netif = load_word(entry);
        if (output_netif != input_netif) {
            uint32_t listener = load_word(entry + 4);
            while (listener != 0) {
                const uint8_t *group = bytes_at(listener);
                if (packet_compare(group, destination, 16) == 0) {
                    if (output_netif != 0)
                        goto forward;
                    goto fallback;
                }
                listener = load_word(group + 24);
            }
        }
        list = load_word(entry + 8);
    }

fallback:
    result = to_underlying_lwip_netif(
        esp_netif_get_handle_from_ifkey("OT_DEF"));
    if (result != input_netif)
        return result;

    destination_word = load_word(destination);
    if ((destination_word | UINT32_C(0xffff7000)) != UINT32_C(0xffff7eff) &&
        (destination_word & UINT32_C(0x8eff)) != UINT32_C(0x04ff))
        return result;

    output_netif =
        to_underlying_lwip_netif(esp_openthread_get_backbone_netif());
    if (output_netif == 0 || output_netif == input_netif)
        return output_netif;

forward:
    packet_copy(filter_source, source, 20);
    packet_copy(filter_destination, destination, 20);
    if (esp_openthread_mcast_filter(filter_source, filter_destination,
                                  input_netif, output_netif) == 0)
        return 0;

    uint16_t payload_length =
        (uint16_t)((uint32_t)packet_length -
                   (transport - (uint32_t)(uintptr_t)ip6));
    uint32_t outgoing = pbuf_alloc(54, payload_length, 640);
    if (outgoing == 0) {
        uint32_t timestamp = esp_log_timestamp();
        return log_return_register(1, log_tag, "E (%lu) %s: %s(%d): Cannot allocate pbuf for multicast forwarding\n", timestamp, log_tag,
                                   "esp_openthread_multicast_forward_packet", 135);
    }

    uint32_t pcb = load_word(protocol == 17 ? s_udp_send_pcb : s_icmp_send_pcb);
    uint8_t *pcb_bytes = bytes_at(pcb);
    pcb_bytes[59] = (uint8_t)(ip6[7] - 1);
    (void)pbuf_take(outgoing, bytes_at(transport), payload_length);
    raw_bind_netif(pcb, 0);
    *(alias_u16 *)(pcb_bytes + 68) = 0;
    pcb_bytes[70] = 0;

    if (raw_sendto_if_src(pcb, outgoing, destination, output_netif, source) != 0) {
        uint32_t timestamp = esp_log_timestamp();
        (void)log_return_register(2, log_tag, "W (%lu) %s: Failed to forward multicast packet\n", timestamp, log_tag);
    }
    return pbuf_free(outgoing);
}
