/*
 * Reconstructed EFR32xG21 RAIL RAC state-derived flags.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

void sli_rail_c73d13c893486a8957d592a72c3034ab(volatile uint8_t *first, volatile uint8_t *second)
{
    const uint32_t state = (REG32(0xb802000c) >> 24) & 15u;
    *first = state == 2 || state == 3;
    *second = state == 1 || state == 5 || state == 11;
}
