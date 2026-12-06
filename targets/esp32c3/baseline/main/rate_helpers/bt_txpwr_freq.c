/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

extern uint32_t bt_chan_pwr_interp(uint32_t, uint8_t);

uint32_t bt_txpwr_freq(uint32_t arg)
{
    volatile uint32_t *const ctrl =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc4u);
    volatile uint32_t *const source =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc0u);
    volatile uint32_t *const data =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x148u);
    uint32_t result;

    for (uint32_t i = 0; i < 85u; ++i) {
        uint32_t reference = *(const uint8_t *)((uintptr_t)arg + 1u);
        result = bt_chan_pwr_interp(arg, (uint8_t)i);

        uint32_t reg = *ctrl;
        *ctrl = (reg & 0xffffff00u) | (3u * i);

        reg = *source;
        *data = (reg & 0xff00ffffu) |
                (((reference - result) & 0xffu) << 16);

        reg = *ctrl;
        *ctrl = reg | 0x200u;

        reg = *ctrl;
        *ctrl = reg & ~0x200u;
    }

    return result;
}
