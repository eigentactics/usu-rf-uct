/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t phy_set_rate(void);

uint32_t pa_reg_opt(void)
{
    return phy_set_rate();
}
