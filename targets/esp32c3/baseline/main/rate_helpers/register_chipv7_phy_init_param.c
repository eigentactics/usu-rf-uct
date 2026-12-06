/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
extern uint8_t chip7_phy_init_ctrl[42];

typedef uint16_t phy_u16_alias __attribute__((__may_alias__));

uint32_t register_chipv7_phy_init_param(uint32_t addr)
{
    static const uint8_t limits[16] = {
        0x02, 0x00, 0x52, 0x52, 0x50, 0x4c, 0x4c, 0x48,
        0x4c, 0x48, 0x48, 0x46, 0x4a, 0x46, 0x46, 0x44
    };
    const volatile uint8_t *src = (const volatile uint8_t *)(uintptr_t)addr;
    volatile uint8_t *param = PHY_PARAM_BYTES;
    volatile uint8_t *ctrl = chip7_phy_init_ctrl;
    uint16_t hi, lo;

    param[242] = src[0];
    param[243] = src[1];

    for (unsigned i = 2; i < 16; ++i) {
        uint8_t value = src[i];
        param[242 + i] = value;
        if ((int8_t)value > (int)limits[i])
            param[242 + i] = limits[i];
    }

    param[260] = src[18];

    for (unsigned i = 0; i < 42; ++i)
        ctrl[i] = src[19 + i];

    for (unsigned i = 0; i < 9; ++i)
        param[261 + i] = src[61 + i];

    hi = src[70];
    lo = src[71];
    *(volatile phy_u16_alias *)(param + 280) = (uint16_t)((hi << 8) | lo);

    param[282] = src[72];

    hi = src[73];
    lo = src[74];
    *(volatile phy_u16_alias *)(param + 284) =
        (uint16_t)(((hi & 0x7fu) << 8) | lo);

    param[286] = src[75];
    param[287] = src[76];

    return addr;
}
