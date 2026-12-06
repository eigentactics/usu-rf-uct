/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

extern uint32_t esp_log_timestamp(void);
extern uint32_t esp_log(int level, const char *tag, const char *format, ...);
extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int8_t tcpip_callback(void (*callback)(void *), void *context);
extern void add_multicast_listener_task(void *context);
extern void remove_multicast_listener_task(void *context);

uint32_t esp_openthread_handle_thread_multicast_listener(
    uint32_t unused, uint32_t event, uint32_t address)
{
    (void)unused;

    uint8_t *context = malloc(20);
    if (context == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail: esp_log(1, .LC0 "OPENTHREAD", .LC3, timestamp, .LC0, __FUNCTION__, 49). */
        return esp_log(1, "OPENTHREAD",
                       "E (%lu) %s: %s(%d): Error handling OpenThread multicast listener: No enough memory\n",
                       timestamp, "OPENTHREAD", __func__, 49);
    }

    /* Preserve the external memcpy call even with builtin optimization. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(context, (const void *)(uintptr_t)address, 16);
    context[16] = 0;

    switch (event) {
    case 0:
        esp_openthread_task_switching_lock_release();
        (void)tcpip_callback(add_multicast_listener_task, context);
        break;
    case 1:
        esp_openthread_task_switching_lock_release();
        (void)tcpip_callback(remove_multicast_listener_task, context);
        break;
    default: {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail: esp_log(1, .LC0, .LC4, timestamp, .LC0). */
        return esp_log(1, "OPENTHREAD", "E (%lu) %s: Unknown OpenThread multicast listener event\n",
                       timestamp, "OPENTHREAD");
    }
    }

    return esp_openthread_task_switching_lock_acquire(UINT32_MAX);
}
