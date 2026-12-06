/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *esp_openthread_get_netif(void);
extern void *to_underlying_lwip_netif(void *);
extern int32_t esp_openthread_multicast_listener_add(uint32_t, void *, void *);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

/* The original tail-jumps to free, leaving its outgoing a0 as the result. */
extern uint32_t free_rv32_result(void *) __asm__("free");

uint32_t add_multicast_listener_task(uint32_t arg)
{
    uint32_t listener[5] = {0};
    void *netif = to_underlying_lwip_netif(esp_openthread_get_netif());

    if (esp_openthread_multicast_listener_add(arg, listener, netif) != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to add OpenThread multicast listener\n", timestamp, "OPENTHREAD");
    }

    return free_rv32_result((void *)(uintptr_t)arg);
}
