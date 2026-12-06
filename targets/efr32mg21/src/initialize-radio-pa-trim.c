/*
 * Reconstructed EFR32xG21 RAIL radio PA trim initialization.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(const volatile uint32_t *)(uintptr_t)(address))

extern volatile uint8_t sli_rail_8d2fc9bfaae0bc31115964511b2e7310;
extern volatile uint8_t sli_rail_3f0d392ae63aa03fb9828289e130e544;
extern volatile uint8_t sli_rail_5140cb7c3d903562f1af973f6b0f27df;
extern volatile uint8_t sli_rail_6724616e7166dbb5467b23ec291a8c3c;
extern const uint32_t sli_rail_2c9cea2e39115970629b2d9e9dce8bc2[];
extern const uint32_t *volatile sli_rail_e119b6e8991410a924ce1e2fa666a230;
extern volatile uint32_t sli_rail_77815a23ee974b1b058991f6802f3a27;
extern volatile uint32_t sli_rail_8bcb7082e48e6ff370e12cbf831416d4;

void sli_rail_538e671f17d827f5e8fbb6213721d612(void)
{
    const uint32_t attenuation = REG32(0xb80207fcu);
    if (attenuation != 0x00ffffffu) {
        sli_rail_8d2fc9bfaae0bc31115964511b2e7310 = attenuation & 63u;
        sli_rail_3f0d392ae63aa03fb9828289e130e544 = 0xf1u;
        sli_rail_5140cb7c3d903562f1af973f6b0f27df = 0xf1u;
    }

    const uint8_t calibration_enabled = sli_rail_6724616e7166dbb5467b23ec291a8c3c;
    const uint32_t revision = REG32(0x0fe08000u);
    const uint32_t *calibration = sli_rail_2c9cea2e39115970629b2d9e9dce8bc2;
    if (calibration_enabled && revision >= 0x05000000u && REG32(0x0fe08250u) != UINT32_MAX) {
        calibration = (const uint32_t *)UINT32_C(0x0fe08250);
    }
    sli_rail_e119b6e8991410a924ce1e2fa666a230 = calibration;
    sli_rail_8bcb7082e48e6ff370e12cbf831416d4 = sli_rail_77815a23ee974b1b058991f6802f3a27 / 6250u;
}
