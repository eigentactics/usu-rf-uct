/*
 * Reconstructed EFR32xG21 RAIL PA supply check.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern volatile uint16_t sli_rail_f79cb613c0d804d5b844145d8d088130;
extern void sli_rail_31e8e9e648a01e5cc4f5a8f5bfb13431(uint32_t condition, uint32_t code);

uint32_t sli_rail_446e19876e72ca2b74e31c09b94a4eea(uint16_t millivolts)
{
    uint32_t accepted = 1;
    if (millivolts && sli_rail_f79cb613c0d804d5b844145d8d088130 < millivolts) {
        sli_rail_f79cb613c0d804d5b844145d8d088130 = 0;
        accepted = 0;
    }
    sli_rail_31e8e9e648a01e5cc4f5a8f5bfb13431(accepted, 4);
    return 0;
}
