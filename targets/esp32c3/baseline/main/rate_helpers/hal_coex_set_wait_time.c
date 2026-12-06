/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void hal_coex_set_wait_time(uint32_t first, uint32_t second)
{
    COEX_REG(COEX_HW_WAIT_TIME0_REG) = (COEX_REG(COEX_HW_WAIT_TIME0_REG) & 0xffff) | (first << 16);
    COEX_REG(COEX_HW_WAIT_TIME1_REG) = (COEX_REG(COEX_HW_WAIT_TIME1_REG) & 0xffff) | (second << 16);
}
