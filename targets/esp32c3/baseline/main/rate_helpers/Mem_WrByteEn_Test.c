/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

uint32_t Mem_WrByteEn_Test(void)
{
    static const char format[] = "test[%d]=%d \n";
    volatile uint8_t test[12];
    int result = 0;

    for (int i = 0; i < 12; ++i) {
        test[i] = (uint8_t)i;
        phy_printf(format, i, i);
    }

    for (int i = 1; i < 12; i += 3)
        test[i] = (uint8_t)(test[i] * 10);

    for (int i = 0; i < 12; ++i)
        result = phy_printf(format, i, (int)test[i]);

    return (uint32_t)result;
}
