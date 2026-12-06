/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t rom2_pll_cap_mem_update(uint32_t adjustment)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc4u);
    volatile uint32_t *const data =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc0u);
    volatile uint32_t *const write_data =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x148u);

    for (uint32_t index = 0; index != 255u; index += 3u) {
        uint32_t ctrl = *control;
        *control = (ctrl & ~0xffu) | index;

        uint32_t raw = *data;
        uint32_t cap = (raw & 0xffu) | ((raw >> 4) & 0x100u);
        uint32_t sum = (cap + adjustment) & 0xffffu;

        /* Sign-extend the high byte using unsigned arithmetic. */
        uint32_t high = (sum >> 8) - ((sum & 0x8000u) ? 0x100u : 0u);
        *write_data = (raw & 0xef00u) | (sum & 0xffu) | (high << 12);

        ctrl = *control;
        *control = ctrl | 0x200u;
        ctrl = *control;
        *control = ctrl & ~0x200u;
    }

    return adjustment;
}
