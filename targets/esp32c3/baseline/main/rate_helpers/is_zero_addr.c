/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t is_zero_addr(void *addr)
{
    const unsigned char *p = addr;
    return (p[0] | p[1] | p[2] | p[3] | p[4] | p[5]) == 0;
}
