/*
 * Reconstructed EFR32xG21 RAIL module power limit update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_3df7437604f0d12376a3089b4cd5e180(const void *configuration);
extern uint32_t sli_rail_446e19876e72ca2b74e31c09b94a4eea(uint16_t millivolts);
extern volatile uint16_t sli_rail_f79cb613c0d804d5b844145d8d088130;

uint32_t sli_rail_16822bd2b86dc02570b9f84b6dbd610e(const void *configuration)
{
    uint32_t limit = sli_rail_3df7437604f0d12376a3089b4cd5e180(configuration);
    if (limit) {
        limit = ((const volatile uint16_t *)configuration)[14];
    }
    sli_rail_f79cb613c0d804d5b844145d8d088130 = (uint16_t)limit;
    return sli_rail_446e19876e72ca2b74e31c09b94a4eea(0);
}
