/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_max_evt_env[];

uint32_t btdm_con_maxevtime_cal_impl(uint32_t a0, uint32_t a1)
{
    volatile uint8_t *env = g_max_evt_env;

    env[1] = (uint8_t)a1;
    env[0] = (uint8_t)a0;
    return a0;
}
