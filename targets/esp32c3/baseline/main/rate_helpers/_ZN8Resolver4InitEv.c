/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t _ZL3TAG[];
extern uint32_t esp_openthread_get_alloc_caps(void);
extern void *heap_caps_calloc(size_t count, size_t size, uint32_t caps);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

uint32_t _ZN8Resolver4InitEv(uint32_t self)
{
    uint32_t *words = (uint32_t *)(uintptr_t)self;
    uint32_t caps = esp_openthread_get_alloc_caps();
    void *allocation = heap_caps_calloc(1, 8, caps);

    words[0] = (uint32_t)(uintptr_t)allocation;
    if (allocation == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail: esp_log(1, TAG, .LC2, timestamp, TAG, .LC1 "Init", 72). */
        esp_log(1, (const char *)_ZL3TAG,
                "E (%lu) %s: %s(%d): No free memory for creating a DNS forwarding transaction\n",
                timestamp, (const char *)_ZL3TAG, "Init", 72);
        return 257;
    }

    words[1] = 1;
    return 0;
}
