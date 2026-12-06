/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint32_t r_hci_pack_bytes(uint32_t source_cursor_addr,
                          uint32_t destination_cursor_addr,
                          uint32_t source_limit,
                          uint32_t destination_limit,
                          uint32_t count)
{
    uint32_t *source_cursor = (uint32_t *)(uintptr_t)source_cursor_addr;
    uint32_t *destination_cursor =
        (uint32_t *)(uintptr_t)destination_cursor_addr;
    uint32_t source = *source_cursor;
    uint32_t status = 0;

    if (source_limit < (uint32_t)(source + count))
        return 1;

    if (destination_limit != 0) {
        uint32_t destination = *destination_cursor;

        if (destination_limit < (uint32_t)(destination + count))
            status = 2;

        memcpy((void *)(uintptr_t)destination,
               (const void *)(uintptr_t)source, (size_t)count);
    }

    *source_cursor += count;
    *destination_cursor += count;
    return status;
}
