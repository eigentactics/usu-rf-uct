/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_prog_state[];

uint32_t r_sch_prog_state_get(void)
{
    return (uint32_t)(uintptr_t)sch_prog_state;
}
