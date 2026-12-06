/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct otInstance;
struct otNetifAddress;
struct otIp6Address;

extern struct otInstance *esp_openthread_get_instance(void);
extern const struct otNetifAddress *otIp6GetUnicastAddresses(struct otInstance *);
extern bool is_openthread_internal_mesh_local_addr(const struct otIp6Address *);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

/* Keep the address copy as an external memcpy call. */
extern void *copy_address(void *, const void *, size_t) __asm__("memcpy");

struct addr_node {
    uint8_t address[16];
    uint8_t untouched_16_19[4];
    uint8_t type;
    uint8_t untouched_21_23[3];
    struct addr_node *next;
};

_Static_assert(sizeof(struct addr_node) == 28, "RV32 node size");
_Static_assert(offsetof(struct addr_node, type) == 20, "RV32 type offset");
_Static_assert(offsetof(struct addr_node, next) == 24, "RV32 link offset");

uint32_t _ZL29get_openthread_netif_ip6_addrv(void)
{
    const struct otNetifAddress *entry =
        otIp6GetUnicastAddresses(esp_openthread_get_instance());
    struct addr_node *head = NULL;

    while (entry != NULL) {
        const unsigned char *bytes = __builtin_assume_aligned(entry, 4);

        if (!is_openthread_internal_mesh_local_addr(
                (const struct otIp6Address *)entry)) {
            uint16_t flags;
            __builtin_memcpy(&flags, bytes + 18, sizeof(flags));

            if ((flags & 1u) != 0) {
                struct addr_node *node = malloc(28);

                if (node == NULL) {
                    uint32_t timestamp = esp_log_timestamp();
                    esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to alloc memory for mdns_ip_addr_t\n", timestamp, "OPENTHREAD");

                    while (head != NULL) {
                        struct addr_node *next = head->next;
                        free(head);
                        head = next;
                    }
                    return 0;
                }

                node->type = 6;
                copy_address(node->address, bytes, 16);
                node->next = head;
                head = node;
            }
        }

        __builtin_memcpy(&entry, bytes + 20, sizeof(entry));
    }

    return (uint32_t)(uintptr_t)head;
}
