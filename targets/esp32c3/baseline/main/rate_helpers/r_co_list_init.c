/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_co_list_init(void *list)
{
    volatile alias_u32 *words = list;

    words[0] = 0;
    words[1] = 0;

    return (uint32_t)(uintptr_t)list;
}
