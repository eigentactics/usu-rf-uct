/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t s_route_entries[];

extern void *esp_openthread_get_instance(void);
extern int otNetDataGetNextOnMeshPrefix(void *instance, uint32_t *iterator,
                                       void *config);
extern void *esp_openthread_get_netif(void);
extern void *to_underlying_lwip_netif(void *netif);
extern bool is_better_route(const void *candidate, const void *current);

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t lwip_hook_ip6_route(uint32_t source, uint32_t destination)
{
    const void *dst = (const void *)(uintptr_t)destination;
    uint32_t iterator = 0;
    _Alignas(uint32_t) uint8_t config[36];
    const uint8_t *best = NULL;

    (void)source;

    for (;;) {
        void *instance = esp_openthread_get_instance();

        if (otNetDataGetNextOnMeshPrefix(instance, &iterator, config) != 0)
            break;

        if ((config[17] & 0x80u) != 0 &&
            memcmp(dst, config, (size_t)(config[16] >> 3)) == 0) {
            void *netif = esp_openthread_get_netif();
            return (uint32_t)(uintptr_t)to_underlying_lwip_netif(netif);
        }
    }

    for (size_t offset = 0; offset < 560; offset += 56) {
        const uint8_t *entry = s_route_entries + offset;

        if (read_le32(entry + 52) != 0 &&
            memcmp(dst, entry, (size_t)(entry[20] >> 3)) == 0 &&
            is_better_route(entry, best)) {
            best = entry;
        }
    }

    return best != NULL ? read_le32(best + 52) : 0;
}
