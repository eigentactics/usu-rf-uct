/*
 * Reconstructed EFR32xG21 RAIL PROTIMER clock conversion setup.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern uint32_t sli_rail_29728e9d96985f5babe5fba5eab67a2d(void);
extern void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t condition, uint32_t file, uint32_t line);
extern volatile uint32_t sli_rail_77815a23ee974b1b058991f6802f3a27;
extern volatile uint32_t sli_rail_28b654493fd84ce3d4a1eafa51d2de06;
extern volatile uint32_t sli_rail_cd01ef0a536530215319ced12540ac0b;
extern volatile uint32_t sli_rail_b12f64a1631cb80aaba93bc7e62c5401;
extern volatile uint32_t sli_rail_ba76bc65df776304e41de87b98615d59;

void sli_rail_a2bb09bbf0f5a66273c06b6551b0acd9(void)
{
    const uint32_t frequency = sli_rail_29728e9d96985f5babe5fba5eab67a2d();
    uint32_t kilo = frequency / 1000;
    sli_rail_77815a23ee974b1b058991f6802f3a27 = frequency;
    uint32_t period = (uint32_t)(((uint64_t)(kilo * 500u) * 256u + 500000u) / 1000000u);
    REG32(0xb801c030) = period - 256u;
    if (!period) {
        sli_rail_205167ae842e22724c3f35c6430eeddb(0, 43, 72);
        period = 1;
    }
    const uint32_t denominator = period * 1000u;
    const uint64_t scale = (((uint64_t)kilo << 40) | (denominator >> 1)) / denominator;
    REG32(0xb801c008) = 0x11102;
    sli_rail_28b654493fd84ce3d4a1eafa51d2de06 = (uint32_t)(scale >> 32);
    sli_rail_cd01ef0a536530215319ced12540ac0b = (uint32_t)scale;
    if (frequency < 1000u) {
        sli_rail_205167ae842e22724c3f35c6430eeddb(0, 43, 155);
        kilo = 1;
    }
    const uint64_t inverse = ((((uint64_t)period << 24) * 1000u) + (kilo >> 1)) / kilo;
    sli_rail_b12f64a1631cb80aaba93bc7e62c5401 = (uint32_t)(inverse >> 32);
    sli_rail_ba76bc65df776304e41de87b98615d59 = (uint32_t)inverse;
    REG32(0xb801c038) = (uint32_t)((scale + 2u) >> 2) - 1u;
}
