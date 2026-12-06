/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t btdm_pwr_state[];

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t btdm_power_state_active_impl(void)
{
    return *(const volatile alias_u32 *)btdm_pwr_state == 0;
}
