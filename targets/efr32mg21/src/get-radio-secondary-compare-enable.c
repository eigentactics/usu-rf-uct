/*
 * Reconstructed EFR32xG21 RAIL secondary radio compare enable query.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_bda0c15173302986042c4866e7e8cb7e(uint32_t channel);

uint32_t sli_rail_bfec06c3853446b08f6723691db14788(void)
{
    return sli_rail_bda0c15173302986042c4866e7e8cb7e(2);
}
