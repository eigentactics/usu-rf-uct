/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_adv_delay_dis[];

uint32_t btdm_disable_adv_delay_impl(uint32_t value)
{
    g_adv_delay_dis[0] = (uint8_t)value;
    return value;
}
