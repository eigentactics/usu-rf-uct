/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t load_link(const void *address)
{
    const unsigned char *p = address;

    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t r_co_list_find(void *list, uint32_t target)
{
    uint32_t link = load_link(list);

    while (link != target && link != 0)
        link = load_link((const void *)(uintptr_t)link);

    return (uint32_t)(link == target);
}
