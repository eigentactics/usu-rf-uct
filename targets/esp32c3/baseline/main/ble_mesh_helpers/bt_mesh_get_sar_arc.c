/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char sar_rx[];

typedef uint16_t sar_halfword_t __attribute__((__may_alias__));

uint8_t bt_mesh_get_sar_arc(void)
{
    const sar_halfword_t value = *(const sar_halfword_t *)(sar_rx + 2);
    return (uint8_t)(value & 3u);
}
