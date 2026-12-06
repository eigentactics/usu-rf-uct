/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t coex_env[4];

uint32_t coex_core_status_get(void)
{
    return coex_env[1];
}
