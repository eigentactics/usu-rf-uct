/*
 * Reconstructed EFR32xG21 RAIL secondary radio state option.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern const volatile uint32_t sli_rail_639739279e8d3d2b15a09f3a35c0cf79[2];

uint32_t sli_rail_436bf61abb715dbe168d75ac0bccdfdf(void)
{
    return (sli_rail_639739279e8d3d2b15a09f3a35c0cf79[1] >> 3) & 1u;
}
