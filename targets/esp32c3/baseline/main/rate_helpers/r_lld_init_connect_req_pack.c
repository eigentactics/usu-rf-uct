/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_lld_init_connect_req_pack(void *dst, void *src)
{
    unsigned char *d = dst;
    const unsigned char *s = src;

    for (unsigned i = 0; i < 8; ++i)
        d[i] = s[i];

    /* Capture both bytes of each halfword before either store. */
    for (unsigned i = 8; i < 16; i += 2) {
        unsigned char lo = s[i];
        unsigned char hi = s[i + 1];
        d[i] = lo;
        d[i + 1] = hi;
    }

    for (unsigned i = 16; i < 22; ++i)
        d[i] = s[i];

    return (uint32_t)(uintptr_t)dst;
}
