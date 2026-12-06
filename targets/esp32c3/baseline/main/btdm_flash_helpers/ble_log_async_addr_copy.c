/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

uint32_t ble_log_async_addr_copy(uint32_t capacity, void *buffer,
                                uint32_t offset, const void *source,
                                uint32_t count)
{
    const uintptr_t base = (uintptr_t)buffer;
    uintptr_t src = (uintptr_t)source;

    while (count != 0) {
        const uint32_t available = capacity - offset;
        const uint32_t chunk = count < available ? count : available;
        void *const dest = (void *)(base + (uintptr_t)offset);

        offset += chunk;

        /* Preserve the external call even for a zero-length chunk. */
        void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
        copy_bytes(dest, (const void *)src, (size_t)chunk);

        src += (uintptr_t)chunk;
        if (offset >= capacity)
            offset = 0;
        count -= chunk;
    }

    return offset;
}
