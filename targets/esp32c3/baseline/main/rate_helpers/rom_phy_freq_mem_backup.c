/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t rom_phy_freq_mem_backup(uint32_t mode, uint32_t buffer_addr)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc4u);
    volatile uint32_t *const read_data =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc0u);
    volatile uint32_t *const write_data =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x148u);
    const uint32_t base = *control & 0xfffffd00u;

    for (uint32_t index = 1; index != 256; index += 3, buffer_addr += 8) {
        volatile uint32_t *const word0 =
            (volatile uint32_t *)(uintptr_t)buffer_addr;
        volatile uint32_t *const word1 =
            (volatile uint32_t *)(uintptr_t)(buffer_addr + 4u);
        const uint32_t select0 = base | (index - 1u);
        const uint32_t select1 = base | index;

        *control = select0;
        if (mode != 0) {
            *word0 = *read_data;
            *control = select1;
            *word1 = *read_data;
        } else {
            *write_data = *word0;
            *control = select0 | 0x200u;
            *control = select0;
            *control = select1;
            *write_data = *word1;
            *control = select1 | 0x200u;
            *control = select1;
        }
    }

    return mode;
}
