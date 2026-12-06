/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef uint16_t nd6_u16 __attribute__((__may_alias__));
typedef uint32_t nd6_u32 __attribute__((__may_alias__));

uint32_t nd6_append_option(uint32_t packet, uint32_t option, uint32_t length)
{
    uint8_t *header = (uint8_t *)(uintptr_t)packet;
    nd6_u16 *total_length = (nd6_u16 *)(header + 8);
    nd6_u16 *segment_length = (nd6_u16 *)(header + 10);

    uint32_t offset = *segment_length;
    uint32_t payload = *(const nd6_u32 *)(header + 4);
    void *result = memcpy((void *)(uintptr_t)(payload + offset),
                          (const void *)(uintptr_t)option, (size_t)length);

    *segment_length = (uint16_t)((uint32_t)*segment_length + length);
    *total_length = (uint16_t)((uint32_t)*total_length + length);

    return (uint32_t)(uintptr_t)result;
}
