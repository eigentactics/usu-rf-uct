/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t s_backbone_netif[];
extern uint8_t s_second_netif[];

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern uint32_t esp_openthread_get_netif(void);
extern uint32_t esp_openthread_second_netif_nd6_init(
    uint32_t netif, const void *config, uint32_t flags);

extern void *copy_config(void *, const void *, size_t) __asm__("memcpy");

uint32_t esp_openthread_border_router_second_netif_init(uint32_t);

/*
 * The object code consumes a1 and a2 as well as a0. Give the C definition
 * all three incoming arguments while exporting the requested ELF symbol.
 * Callers taking the initialization path must supply all three ABI arguments.
 */
uint32_t second_netif_init_abi(uint32_t netif, const void *config, uint32_t flags)
    __asm__("esp_openthread_border_router_second_netif_init");

typedef uint32_t netif_word __attribute__((__may_alias__));

uint32_t second_netif_init_abi(uint32_t netif, const void *config, uint32_t flags)
{
    static const char backbone_reason[] = "backbone netif";
    static const char thread_reason[] = "openthread netif";

    if (netif == 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Second netif not set\n", timestamp, "OPENTHREAD", "esp_openthread_border_router_second_netif_init", 196);
        return 259;
    }

    volatile netif_word *const backbone =
        (volatile netif_word *)(void *)s_backbone_netif;

    if (*backbone == netif || esp_openthread_get_netif() == netif) {
        uint32_t timestamp = esp_log_timestamp();
        const char *reason =
            (*backbone == netif) ? backbone_reason : thread_reason;
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): The second netif cannot be same with %s\n", timestamp, "OPENTHREAD", "esp_openthread_border_router_second_netif_init", 197, reason);
        return UINT32_MAX;
    }

    _Alignas(uint32_t) uint8_t config_copy[20];
    copy_config(config_copy, config, sizeof config_copy);

    uint32_t result =
        esp_openthread_second_netif_nd6_init(netif, config_copy, flags);
    if (result != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to initialize nd6 of the second netif\n", timestamp, "OPENTHREAD", "esp_openthread_border_router_second_netif_init", 200);
        return result;
    }

    *(volatile netif_word *)(void *)s_second_netif = netif;
    return 0;
}
