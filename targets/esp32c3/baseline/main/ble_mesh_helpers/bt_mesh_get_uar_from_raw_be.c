/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Allow halfword accesses to the destination's packed field storage. */
typedef uint16_t uar_halfword __attribute__((__may_alias__));

void *bt_mesh_get_uar_from_raw_be(void *dst, const uint8_t *raw)
{
    volatile uar_halfword *field = (volatile uar_halfword *)dst;
    volatile unsigned char *out = (volatile unsigned char *)dst;
    const volatile unsigned char *in = raw;

    uint16_t first = in[0];
    uint16_t old = *field;
    *field = (uint16_t)((old & 0xfffeu) | (first >> 7));

    uint16_t high = in[0];
    uint16_t low = in[1];
    uint16_t flag = *field & 1u;
    *field = (uint16_t)((((high & 0x7fu) << 8) | low) << 1 | flag);

    if (flag != 0u) {
        out[2] = in[2];
    }

    /* The original returns with a0 unchanged. */
    return dst;
}
