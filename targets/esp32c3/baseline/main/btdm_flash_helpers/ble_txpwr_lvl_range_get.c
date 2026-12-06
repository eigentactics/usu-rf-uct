/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Bind this reference to the original rf_txpwr.o data. If .LANCHOR0 is
 * local to that object, it must be exposed when linking this replacement.
 */
extern volatile uint8_t txpwr_range_bytes[2] __asm__("w59_rf_txpwr_LANCHOR0");

uint8_t *ble_txpwr_lvl_range_get(uint8_t *out0, uint8_t *out1)
{
    if (out0 != 0)
        *(volatile uint8_t *)out0 = txpwr_range_bytes[1];

    if (out1 != 0)
        *(volatile uint8_t *)out1 = txpwr_range_bytes[0];

    /* The original leaves RV32 register a0 unchanged. */
    return out0;
}
