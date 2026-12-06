/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

extern void phy_freq_module_resetn(void);

uint32_t wait_freq_set_busy(void)
{
    volatile uint32_t *const timer = (volatile uint32_t *)(uintptr_t)0x60035000u;
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x168u);
    const uint32_t start = *timer;
    uint32_t was_busy = 0;

    while ((*status & UINT32_C(0x80000000)) != 0u) {
        const uint32_t now = *timer;
        was_busy = 1;
        if ((uint32_t)(now - start) > 1000u) {
            phy_freq_module_resetn();
            phy_printf("phy wait timeout\n");
            break;
        }
    }

    return was_busy;
}
