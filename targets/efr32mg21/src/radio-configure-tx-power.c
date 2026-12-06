/*
 * Reconstructed EFR32xG21 RAIL TX power settings with PA supply check.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_446e19876e72ca2b74e31c09b94a4eea(uint16_t millivolts);
extern uint32_t sli_rail_0d03c198f5f2a0e358f87f76b3e7eaa4(void *handle, const void *configuration);

uint32_t RAIL_ConfigTxPower(void *handle, const void *configuration)
{
    const uint16_t millivolts = ((const volatile uint16_t *)configuration)[1];
    sli_rail_446e19876e72ca2b74e31c09b94a4eea(millivolts);
    if (((const volatile uint32_t *)handle)[60]) {
        return 2;
    }
    return sli_rail_0d03c198f5f2a0e358f87f76b3e7eaa4(handle, configuration);
}
