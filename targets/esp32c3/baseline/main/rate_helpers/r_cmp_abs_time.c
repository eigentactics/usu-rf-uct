/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_cmp_abs_time(void *a, void *b)
{
    uint32_t lhs = load_le32((const unsigned char *)a + 8);
    uint32_t rhs = load_le32((const unsigned char *)b + 8);
    uint32_t diff = lhs - rhs;

    return (diff >> 22) & 1u;
}
