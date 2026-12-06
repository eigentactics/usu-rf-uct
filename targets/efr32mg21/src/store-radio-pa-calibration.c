/*
 * Reconstructed EFR32xG21 RAIL stored PA calibration setting.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern volatile uint8_t sli_rail_6724616e7166dbb5467b23ec291a8c3c;

void sli_rail_fdb72a38ba19fe991e9d245e317c2d16(uint32_t enabled)
{
    sli_rail_6724616e7166dbb5467b23ec291a8c3c = (uint8_t)enabled;
}
