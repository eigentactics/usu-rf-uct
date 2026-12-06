/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t misc_msg_handler_tab[];

uint32_t r_misc_msg_handler_tab_p_get(void)
{
    return (uint32_t)(uintptr_t)misc_msg_handler_tab;
}
