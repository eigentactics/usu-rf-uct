/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

typedef uint32_t (*pa_i2c_callback_t)(uint32_t, uint32_t, uint32_t,
                                     uint32_t, uint32_t, uint32_t);

uint32_t pa_i2c_track(uint32_t input)
{
    pa_i2c_callback_t callback = (pa_i2c_callback_t)g_phyFuns->i2c_write_mask;
    uint32_t setting;

    if (input <= 3u) {
        /* phy_param.temp_code, read byte by byte as retail does */
        const unsigned temp = offsetof(struct phy_param, temp_code);
        uint32_t raw = (uint32_t)PHY_PARAM_BYTES[temp]
                     | ((uint32_t)PHY_PARAM_BYTES[temp + 1] << 8);
        setting = (raw != 0u && raw < 0x8000u) ? 6u : 4u;
    } else if ((uint8_t)(input - 21u) <= 2u || (input & 0xfbu) == 8u) {
        setting = 8u;
    } else {
        setting = 6u;
    }

    uint32_t result = callback(107u, 0u, 3u, 3u, 0u, setting);
    PHY_PARAM_BYTES[191] = (uint8_t)setting;
    return result;
}
