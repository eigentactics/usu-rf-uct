/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_power_state_active_impl(void);

uint32_t btdm_power_state_active(void)
{
    return btdm_power_state_active_impl();
}
