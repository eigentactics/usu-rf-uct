/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t cmd_polling_test0(uint32_t value)
{
    return (uint32_t)phy_printf("g%x\n", (unsigned int)value);
}
