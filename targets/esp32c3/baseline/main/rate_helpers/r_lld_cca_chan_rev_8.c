/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_lld_cca_chan_rev_8(uint32_t x)
{
    uint32_t a = (x * UINT32_C(0x0802)) & UINT32_C(0x22110);
    uint32_t b = (x * UINT32_C(0x8020)) & UINT32_C(0x88440);
    uint32_t product = (a | b) * UINT32_C(0x10101);

    return (product >> 16) & UINT32_C(0xff);
}
