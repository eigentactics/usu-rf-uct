/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t pp_allow_cut_sevt;

uint32_t pp_can_cut_sevt(void)
{
    return pp_allow_cut_sevt;
}
