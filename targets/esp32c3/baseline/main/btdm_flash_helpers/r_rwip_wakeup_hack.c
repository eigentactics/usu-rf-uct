/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void r_rwip_wakeup(void);
extern uint32_t r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern volatile uint32_t btdm_pwr_state;

uint32_t r_rwip_wakeup_hack(void)
{
    r_rwip_wakeup();

    *(volatile uint32_t *)(uintptr_t)0x6003100cu = 0x00600009u;

    uint32_t reg0 = *(volatile uint32_t *)(uintptr_t)0x60042000u;
    uint32_t reg8 = *(volatile uint32_t *)(uintptr_t)0x60042008u;
    uint32_t power_state = btdm_pwr_state;

    return r_ble_log_internal_x3(0x200b023eu, reg0, reg8, power_state);
}
