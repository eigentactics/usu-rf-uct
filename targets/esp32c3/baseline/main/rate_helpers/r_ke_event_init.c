/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t ke_event_env[];

uint32_t r_ke_event_init(void)
{
    return (uint32_t)(uintptr_t)memset(ke_event_env, 0, 64);
}
