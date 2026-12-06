/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_netif_listener_lists[];

extern int32_t leave_multicast_group_on_backbone_netif(void *netif,
                                                       void *listener);
extern void free_multicast_listener(void *listener);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

/* Observe the RV32 a0 value left by the actual free symbol. */
extern uint32_t free_rv32(void *ptr) __asm__("free");

typedef uint32_t alias_word_t __attribute__((__may_alias__));

static inline uint32_t load_word(const void *address)
{
    return *(const alias_word_t *)address;
}

uint32_t free_all_netif_listener_list(void)
{
    /* The empty-list path leaves the incoming a0 unchanged. */
    register uint32_t entry_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(entry_a0) : : "memory");
    uint32_t result = entry_a0;

    uint8_t *node = (uint8_t *)(uintptr_t)load_word(s_netif_listener_lists);
    const char *tag = "OPENTHREAD";

    while (node != 0) {
        uint8_t *next_node = (uint8_t *)(uintptr_t)load_word(node + 8);
        uint8_t *listener = (uint8_t *)(uintptr_t)load_word(node + 4);

        while (listener != 0) {
            void *netif = (void *)(uintptr_t)load_word(node);
            uint8_t *next_listener =
                (uint8_t *)(uintptr_t)load_word(listener + 24);

            if (leave_multicast_group_on_backbone_netif(netif, listener) != 0) {
                uint32_t timestamp = esp_log_timestamp();
                esp_log(1, tag, "E (%lu) %s: Failed to leave multicast group\n", timestamp, tag);
            }

            free_multicast_listener(listener);
            listener = next_listener;
        }

        result = free_rv32(node);
        node = next_node;
    }

    *(alias_word_t *)(void *)s_netif_listener_lists = 0;
    return result;
}
