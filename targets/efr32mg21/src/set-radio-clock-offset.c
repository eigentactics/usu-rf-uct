/*
 * Reconstructed EFR32xG21 RAIL clock offset register programming.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define CLOCK_OFFSET_CLEAR (*(volatile uint32_t *)UINT32_C(0xb800e020))
#define CLOCK_OFFSET_SET (*(volatile uint32_t *)UINT32_C(0xb800d020))

uint32_t sli_rail_d0624f6fcee08e0118682e206e15dbd7(int8_t offset)
{
    uint8_t actual = (uint8_t)offset;
    if (offset != INT8_MIN) {
        actual = offset > 77 ? 127 : (uint8_t)(offset + 50);
    }
    CLOCK_OFFSET_CLEAR = UINT8_MAX;
    CLOCK_OFFSET_SET = actual;
    return 0;
}
