/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

typedef struct otInstance otInstance;

extern int32_t nat64_netif_init(void);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);
extern otInstance *esp_openthread_get_instance(void);
extern void otNat64SetEnabled(otInstance *instance, bool enabled);

uint32_t nat64_init(void)
{
    int32_t status = nat64_netif_init();

    if (status != 0) {
        uint32_t timestamp = esp_log_timestamp();
        const char *tag = "NAT64";
        esp_log(1, tag, "E (%lu) %s: %s(%d): Failed to initialize nat64 interface\n", timestamp, tag, "nat64_init", 29);
    } else {
        otNat64SetEnabled(esp_openthread_get_instance(), true);
    }

    return (uint32_t)status;
}
