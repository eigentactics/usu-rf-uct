/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t uar_halfword __attribute__((__may_alias__));

/* Preserve all 32 bits returned in a0 by the external helper. */
extern uint32_t bt_mesh_ext_get_le16(const uint8_t *raw);

uint32_t bt_mesh_get_uar_from_raw_le(void *uar, const uint8_t *raw)
{
    volatile uar_halfword *const header = (volatile uar_halfword *)uar;
    volatile uint8_t *const dst = (volatile uint8_t *)uar;
    const volatile uint8_t *const src = raw;

    uint32_t first = *header;
    uint32_t raw_first = src[0];
    *header = (uint16_t)((first & ~UINT32_C(1)) |
                         (raw_first & UINT32_C(1)));

    uint32_t ret = bt_mesh_ext_get_le16(raw) & ~UINT32_C(1);
    uint32_t low_bit = *header & UINT32_C(1);
    *header = (uint16_t)(ret | low_bit);

    if (low_bit != 0)
        dst[2] = src[2];

    return ret;
}
