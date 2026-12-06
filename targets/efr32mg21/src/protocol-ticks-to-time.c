/*
 * Reconstructed EFR32xG21 RAIL fixed-point conversion from protocol ticks.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern const volatile uint32_t sli_rail_b12f64a1631cb80aaba93bc7e62c5401;
extern const volatile uint32_t sli_rail_ba76bc65df776304e41de87b98615d59;

uint32_t sli_rail_3d752c35229134eb0acd91db488d7c4c(uint64_t ticks)
{
    uint32_t low = (uint32_t)ticks;
    uint32_t epoch = (uint32_t)(ticks >> 32);
    uint32_t integral = sli_rail_b12f64a1631cb80aaba93bc7e62c5401 * low + (epoch << 30);
    uint64_t fraction = (uint64_t)sli_rail_ba76bc65df776304e41de87b98615d59 * low;
    return integral + (uint32_t)((fraction + UINT32_C(0x80000000)) >> 32);
}
