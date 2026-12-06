/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ble_log_async_length_get(const uint8_t *buffer, uint32_t offset,
                                  uint32_t capacity)
{
    uint32_t low = buffer[offset];
    uint32_t next = offset + 1u;

    if (next >= capacity)
        next = 0;

    return low | ((uint32_t)buffer[next] << 8);
}
