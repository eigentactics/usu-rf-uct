/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t tsens_temp_read1(void);

__attribute__((weak))
uint32_t phy_get_tsens_value(void)
{
    return tsens_temp_read1();
}
