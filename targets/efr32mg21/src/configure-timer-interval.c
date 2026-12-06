/*
 * Reconstructed EFR32xG21 RAIL radio timer wake interval configuration.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define WAKE_INTERVAL_CLEAR (*(volatile uint32_t *)UINT32_C(0xb800e088))
#define WAKE_INTERVAL_SET (*(volatile uint32_t *)UINT32_C(0xb800d088))
#define CLOCK_STATUS (*(const volatile uint32_t *)UINT32_C(0xb800c020))

extern uint64_t sli_rail_7d3a1869e513ae489062baee556a687c(uint32_t interval);
extern uint32_t sli_rail_cce7d85484c61679fa453be43f3b41ca(uint64_t cycles);
extern uint32_t sli_rail_d0624f6fcee08e0118682e206e15dbd7(uint32_t parameter);

uint32_t sli_rail_eb6f34a2268d3b32720b4d89954f3a69(uint32_t interval, uint32_t parameter)
{
    uint64_t cycles = sli_rail_7d3a1869e513ae489062baee556a687c(interval);
    uint32_t exponent = sli_rail_cce7d85484c61679fa453be43f3b41ca(cycles - (cycles >> 7));
    if (exponent == UINT8_MAX) {
        return 33;
    }
    WAKE_INTERVAL_CLEAR = 15;
    WAKE_INTERVAL_SET = exponent | 16u;
    if ((CLOCK_STATUS & UINT8_MAX) == 128) {
        return 2;
    }
    return sli_rail_d0624f6fcee08e0118682e206e15dbd7(parameter);
}
