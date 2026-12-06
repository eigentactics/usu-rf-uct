/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_initor_evt_end_type_check;

uint32_t r_lld_init_evt_end_type_check_state_set(uint32_t state)
{
    g_initor_evt_end_type_check = (uint8_t)state;
    return state;
}
