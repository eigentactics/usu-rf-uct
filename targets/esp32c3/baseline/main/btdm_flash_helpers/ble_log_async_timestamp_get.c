/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* Use a separate C identifier so the compiler keeps the external calls. */
extern void *timestamp_memcpy(void *dst, const void *src, size_t n)
    __asm__("memcpy");

uint32_t ble_log_async_timestamp_get(const uint8_t *buffer,
                                     uint32_t offset,
                                     uint32_t capacity)
{
    uint32_t start = offset + 2u;
    if (start >= capacity)
        start -= capacity;

    uint32_t tail = capacity - start;
    const uint8_t *src = buffer + start;
    uint32_t timestamp = 0;

    if (tail >= 4u) {
        /* Preserve the original word load and its alignment behavior. */
        __asm__ volatile ("lw %0, 0(%1)"
                          : "=r"(timestamp)
                          : "r"(src)
                          : "memory");
    } else {
        timestamp_memcpy(&timestamp, src, tail);
        timestamp_memcpy((unsigned char *)&timestamp + tail,
                         buffer, 4u - tail);
    }

    return timestamp;
}
