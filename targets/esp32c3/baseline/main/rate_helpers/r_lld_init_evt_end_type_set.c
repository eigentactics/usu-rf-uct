/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_initor_evt_end_abort;

uint32_t r_lld_init_evt_end_type_set(uint32_t value)
{
    g_initor_evt_end_abort = (uint8_t)value;
    return value;
}
