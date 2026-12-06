/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t cmd_polling_test2(uint32_t address)
{
    const volatile uint32_t *words =
        (const volatile uint32_t *)(uintptr_t)address;
    uint32_t second = words[1];
    uint32_t first = words[0];

    return (uint32_t)phy_printf("k%x,%x\n", (unsigned int)first,
                               (unsigned int)second);
}
