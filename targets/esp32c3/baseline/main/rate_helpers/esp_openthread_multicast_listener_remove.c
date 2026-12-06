/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

extern uint8_t s_netif_listener_lists[];

struct ip6_addr;
extern uint32_t esp_log_timestamp(void);
extern char *ip6addr_ntoa(const struct ip6_addr *);
extern void esp_log(int, const char *, const char *, ...);
extern uint32_t leave_multicast_group_on_backbone_netif(uint32_t, uint32_t);
extern void free_multicast_listener(void *);

/* The archive stores these fields as aligned, 32-bit RV32 words. */
typedef uint32_t alias_word __attribute__((__may_alias__));

static inline uint32_t read_word(uintptr_t base, unsigned offset)
{
    return *(const alias_word *)(base + offset);
}

static inline void write_word(uintptr_t base, unsigned offset, uint32_t value)
{
    *(alias_word *)(base + offset) = value;
}

uint32_t esp_openthread_multicast_listener_remove(uint32_t group_addr,
                                                  uint32_t source_addr,
                                                  uint32_t netif)
{
    const void *group = (const void *)(uintptr_t)group_addr;
    const void *source = (const void *)(uintptr_t)source_addr;
    uint32_t first_word = read_word(group_addr, 0);

    if ((first_word & 0xffu) != 0xffu)
        return 258u;

    if ((((first_word & 0x8fffu) - 511u) & ~UINT32_C(0x100)) == 0)
        return 0;

    uint32_t timestamp = esp_log_timestamp();
    const char *group_text = ip6addr_ntoa((const struct ip6_addr *)group);
    /* Retail: esp_log(3, .LC0 "OPENTHREAD", fmt, timestamp, .LC0, ip6addr_ntoa(group)). */
    esp_log(3, "OPENTHREAD", "I (%lu) %s: Multicast listener remove: %s\n\n", timestamp, "OPENTHREAD", group_text);

    uint32_t list = read_word((uintptr_t)s_netif_listener_lists, 0);
    while (list != 0 && read_word(list, 0) != netif)
        list = read_word(list, 8);
    if (list == 0)
        return 261u;

    uint32_t previous_listener = 0;
    uint32_t listener = read_word(list, 4);
    while (listener != 0 &&
           memcmp((const void *)(uintptr_t)listener, group, 16) != 0) {
        previous_listener = listener;
        listener = read_word(listener, 24);
    }
    if (listener == 0)
        return 261u;

    uint32_t entry = read_word(listener, 20);
    if (read_word(entry, 20) == 0 &&
        memcmp((const void *)(uintptr_t)entry, source, 16) == 0) {
        uint32_t result =
            leave_multicast_group_on_backbone_netif(netif, group_addr);
        if (result != 0)
            return result;

        uint32_t next = read_word(listener, 24);
        if (previous_listener != 0)
            write_word(previous_listener, 24, next);
        else
            write_word(list, 4, next);
        free_multicast_listener((void *)(uintptr_t)listener);
        return 0;
    }

    /* A singleton that failed the first comparison is compared again here. */
    uint32_t previous_entry = 0;
    while (entry != 0) {
        int comparison = memcmp((const void *)(uintptr_t)entry, source, 16);
        uint32_t next = read_word(entry, 20);
        if (comparison == 0) {
            write_word(previous_entry != 0 ? previous_entry : listener, 20, next);
            free((void *)(uintptr_t)entry);
            return 0;
        }
        previous_entry = entry;
        entry = next;
    }

    return 261u;
}
