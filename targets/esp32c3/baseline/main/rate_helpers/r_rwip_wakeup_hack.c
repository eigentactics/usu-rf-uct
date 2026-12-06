/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_rwip_wakeup(void);

uint32_t r_rwip_wakeup_hack(void)
{
    uint32_t result = r_rwip_wakeup();
    *(volatile uint32_t *)(uintptr_t)0x6003100Cu = 0x00600009u;
    return result;
}
