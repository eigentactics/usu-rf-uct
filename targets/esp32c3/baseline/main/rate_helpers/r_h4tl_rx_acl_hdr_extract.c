/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_h4tl_rx_acl_hdr_extract(void *src, void *dst)
{
    const unsigned char *in = src;
    unsigned char *out = dst;

    unsigned char hi = in[13];
    unsigned char lo = in[12];
    out[2] = lo;
    out[3] = hi;

    hi = in[11];
    lo = in[10];
    out[0] = lo;
    out[1] = hi;

    return (uint32_t)(uintptr_t)src;
}
