/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef struct {
    uint32_t words[4];
    uint8_t zone;
} mld_ip6_addr_t;

extern int32_t esp_openthread_multicast_listener_add(
    const mld_ip6_addr_t *, const mld_ip6_addr_t *, uint32_t);
extern int32_t esp_openthread_multicast_listener_remove(
    const mld_ip6_addr_t *, const mld_ip6_addr_t *, uint32_t);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

uint32_t handle_mld_input(uint32_t ip_header, uint32_t mld_message,
                          uint32_t length, uint32_t netif)
{
    if (length <= 23u) {
        return 0;
    }

    const uint8_t *ip = (const uint8_t *)(uintptr_t)ip_header;
    const uint8_t *mld = (const uint8_t *)(uintptr_t)mld_message;
    const uint8_t type = mld[0];
    mld_ip6_addr_t source;
    mld_ip6_addr_t group;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    copy(source.words, ip + 8, 16);
    source.zone = 0;
    copy(group.words, mld + 8, 16);
    group.zone = 0;

    int32_t result;
    if (type == 131u) {
        result = esp_openthread_multicast_listener_add(&group, &source, netif);
    } else {
        result = esp_openthread_multicast_listener_remove(&group, &source, netif);
    }

    if (result != 0) {
        const uint32_t timestamp = esp_log_timestamp();
        const char *tag = "OPENTHREAD";
        if (type == 131u) {
            esp_log(1, tag, "E (%lu) %s: Failed to add backbone multicast listener\n", timestamp, tag);
        } else {
            esp_log(1, tag, "E (%lu) %s: Failed to remove backbone multicast listener\n", timestamp, tag);
        }
    }

    return 0;
}
