/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t pp_allow_cut_sevt;

void pp_set_cut_evt(uint32_t value)
{
    pp_allow_cut_sevt = (uint8_t)value;
}
