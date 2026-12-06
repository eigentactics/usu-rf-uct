/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t h4tl_u16_alias __attribute__((__may_alias__));

uint32_t r_h4tl_rx_cmd_hdr_extract(void *src, void *dst)
{
    const volatile unsigned char *in = src;
    volatile unsigned char *out = dst;
    uint16_t hi = in[11];
    uint16_t lo = in[10];

    *(volatile h4tl_u16_alias *)dst = (uint16_t)((hi << 8) | lo);
    out[2] = in[12];

    return (uint32_t)(uintptr_t)src;
}
