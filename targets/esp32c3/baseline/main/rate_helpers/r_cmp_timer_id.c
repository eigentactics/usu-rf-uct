/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_cmp_timer_id(void *timer, uint32_t id)
{
    const unsigned char *p = timer;
    uint32_t high = (uint32_t)p[4] | ((uint32_t)p[5] << 8);

    if (high != (id >> 16))
        return 0;

    uint32_t low = (uint32_t)p[6] | ((uint32_t)p[7] << 8);
    return low == (id & UINT32_C(0xffff));
}
