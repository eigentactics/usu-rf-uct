/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_netif[];
extern uint8_t s_netif_ra_enabled[];

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern uint32_t icmp6_raw_recv_handler(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t);
extern uint32_t is_address_from_netif(const void *, uint32_t);
extern void notify_lwip_send_ra(uint32_t);

/* Keep the call to memcpy rather than expanding it as a compiler builtin. */
extern void *copy_address(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t half_alias __attribute__((__may_alias__));

uint32_t icmp6_recv_second_handler(uint32_t arg, uint32_t pcb, uint32_t packet)
{
    uint32_t incoming_a3;

    /* The original forwards the incoming a3 even though the prototype omits it. */
    __asm__ volatile ("mv %0, a3" : "=r"(incoming_a3) : : "a3", "memory");

    const uint8_t *p = (const uint8_t *)(uintptr_t)packet;
    const volatile half_alias *length =
        (const volatile half_alias *)(p + 8);

    if (*length <= 40u) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Secondary netif received pbuf with unexpected length: %u\n", timestamp, "OPENTHREAD", (unsigned int)*length);
        return 0;
    }

    const volatile word_alias *netif_slot =
        (const volatile word_alias *)(const void *)s_netif;
    const volatile word_alias *payload_slot =
        (const volatile word_alias *)(p + 4);
    uint32_t netif = *netif_slot;
    uint32_t original_payload = *payload_slot;

    if (icmp6_raw_recv_handler(arg, pcb, packet, incoming_a3, netif) != 0)
        return 0;

    uint32_t source_address[5];
    copy_address(source_address,
                 (const uint8_t *)(uintptr_t)original_payload + 8,
                 sizeof source_address);

    const uint8_t *payload = (const uint8_t *)(uintptr_t)*payload_slot;
    if (payload[40] == 133u &&
        is_address_from_netif(source_address, *netif_slot) == 0 &&
        s_netif_ra_enabled[0] != 0) {
        notify_lwip_send_ra(4);
    }

    return 0;
}
