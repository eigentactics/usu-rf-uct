/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t correct_rfpll_offset(uint32_t value, uint32_t mode, uint32_t state_addr)
{
    volatile uint16_t *const state = (volatile uint16_t *)(uintptr_t)state_addr;
    const uint32_t product = value * (mode == 0 ? 9u : 27u);
    const uint32_t next_bits = (product >> (mode == 0 ? 2u : 3u)) & 0xffffu;
    const uint32_t prev_bits = *state;
    const int32_t next = (int32_t)next_bits -
                         ((next_bits & 0x8000u) ? 65536 : 0);

    if (next_bits != prev_bits) {
        const int32_t prev = (int32_t)prev_bits -
                             ((prev_bits & 0x8000u) ? 65536 : 0);
        const uint32_t delta = (uint32_t)(next - prev);
        volatile uint32_t *const control =
            (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc4u);
        volatile uint32_t *const source =
            (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc0u);
        volatile uint32_t *const target =
            (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x148u);
        uint32_t step = 1u;

        do {
            uint32_t reg = *control;
            *control = (reg & 0xffffff00u) | step;

            const uint32_t base = *source;
            step = (step + 3u) & 0xffu;
            *target = ((base & 0x00ffffffu) + delta) |
                      (base & 0xff000000u);

            reg = *control;
            *control = reg | 0x200u;
            reg = *control;
            *control = reg & ~0x200u;
        } while (step != 0);

        *state = (uint16_t)next_bits;
    }

    return (uint32_t)next;
}
