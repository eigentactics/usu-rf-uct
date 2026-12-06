/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t bt_mesh_uar_elem_count(const void *elem)
{
    uint32_t flags;

    __asm__ volatile ("lhu %0, 0(%1)"
                      : "=r" (flags)
                      : "r" (elem)
                      : "memory");

    if ((flags & 1u) == 0u)
        return 1u;

    return ((const volatile unsigned char *)elem)[2];
}
