/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sc_restart_flag;

uint32_t set_delay_restart_flag(uint32_t flag)
{
    uint32_t normalized = (flag != 0u);
    sc_restart_flag = (uint8_t)normalized;
    return normalized;
}
