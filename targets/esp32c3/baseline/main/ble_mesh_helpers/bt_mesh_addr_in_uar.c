/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

typedef uint16_t uar_word_t __attribute__((__may_alias__));

bool bt_mesh_addr_in_uar(const void *uar, uint16_t addr)
{
    const uint32_t header = *(const volatile uar_word_t *)uar;
    const uint32_t start = header >> 1;

    if ((uint32_t)addr < start)
        return false;

    uint32_t count = 1;
    if (header & 1u)
        count = ((const volatile unsigned char *)uar)[2];

    return (uint32_t)addr < start + count;
}
