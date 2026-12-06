/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t pp_need_cut_rx;

void pp_set_cut_rx(uint32_t value)
{
    pp_need_cut_rx = (uint8_t)value;
}
