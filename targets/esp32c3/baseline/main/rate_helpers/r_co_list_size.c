/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uintptr_t load_link(const void *address)
{
    const unsigned char *p = address;

    return (uintptr_t)((uint32_t)p[0]
                     | ((uint32_t)p[1] << 8)
                     | ((uint32_t)p[2] << 16)
                     | ((uint32_t)p[3] << 24));
}

uint32_t r_co_list_size(void *list)
{
    uintptr_t node = load_link(list);
    uint16_t count = 0;

    while (node != 0) {
        count = (uint16_t)(count + 1u);
        node = load_link((const void *)node);
    }

    return (uint32_t)count;
}
