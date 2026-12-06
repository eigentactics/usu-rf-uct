/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_lld_cca_chan_mam(uint32_t x, uint32_t y)
{
    return (x * 17u + y) & 0xFFFFu;
}
