/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

extern uint32_t phy_i2c_enter_critical(void) __attribute__((weak));
extern uint32_t phy_i2c_exit_critical(uint32_t state) __attribute__((weak));

__attribute__((section(".iram1")))
uint32_t rom1_i2c_master_reset(void)
{
    uint32_t state = phy_i2c_enter_critical();
    volatile uint32_t *const reg0 =
        (volatile uint32_t *)(uintptr_t)DR_REG_RTC_I2C_BASE;
    volatile uint32_t *const reg1 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x4u);
    const uint32_t busy_mask = UINT32_C(0x02000000);
    const uint32_t reset_value = UINT32_C(0x04000000);

    if ((*reg0 & busy_mask) != 0u) {
        *reg0 = reset_value;
        while ((*reg0 & busy_mask) != 0u) {
        }
    }

    if ((*reg1 & busy_mask) != 0u) {
        *reg1 = reset_value;
        while ((*reg1 & busy_mask) != 0u) {
        }
    }

    return phy_i2c_exit_critical(state);
}
