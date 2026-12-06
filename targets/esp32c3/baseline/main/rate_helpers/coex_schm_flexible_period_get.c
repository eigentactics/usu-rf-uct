/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

uint8_t coex_schm_flexible_period_get(void)
{
    return coex_schm_env.flexible_period;
}
