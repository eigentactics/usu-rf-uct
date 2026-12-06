/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

/* .LANCHOR1: the unnamed 32-bit counter used by this routine. */
static uint32_t polling_test3_counter;

uint32_t cmd_polling_test3(void)
{
    uint32_t next = polling_test3_counter + UINT32_C(1);
    polling_test3_counter = next;
    return (uint32_t)phy_printf("l%d\n", (int)(int32_t)next);
}
