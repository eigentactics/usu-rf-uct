/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_rf_sleep(void);

uint32_t r_rf_sleep_hack(void)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60042000u;
    uint32_t value = *reg;
    *reg = value & ~UINT32_C(0x10);
    return r_rf_sleep();
}
