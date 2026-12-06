/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sc_restart_flag;

uint32_t get_delay_restart_flag(void)
{
    return (uint32_t)sc_restart_flag;
}
