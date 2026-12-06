/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t btdm_pwr_state[];

uint32_t btdm_get_power_state_impl(void)
{
    return btdm_pwr_state[0];
}
