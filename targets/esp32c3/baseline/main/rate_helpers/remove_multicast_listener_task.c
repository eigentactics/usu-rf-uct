/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *esp_openthread_get_netif(void);
extern void *to_underlying_lwip_netif(void *netif);
extern int32_t esp_openthread_multicast_listener_remove(
    const void *address, void *scratch, void *netif);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

/* The original tail call leaves free's post-call a0 as the result. */
extern uint32_t free_and_read_a0(void *ptr) __asm__("free");

uint32_t remove_multicast_listener_task(uint32_t arg)
{
    uint32_t scratch[5] = {0};
    void *address = (void *)(uintptr_t)arg;
    void *netif = to_underlying_lwip_netif(esp_openthread_get_netif());

    if (esp_openthread_multicast_listener_remove(address, scratch, netif) != 0) {
        uint32_t timestamp = esp_log_timestamp();
        const char *tag = "OPENTHREAD";
        esp_log(1, tag, "E (%lu) %s: Failed to remove OpenThread multicast listener\n", timestamp, tag);
    }

    return free_and_read_a0(address);
}
