/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern int phy_printf(const char *, ...);

typedef uint32_t (*pbus_read_fn)(uint32_t, uint32_t);

static uint32_t pbus_read(uint32_t port, uint32_t selector)
{
    return ((pbus_read_fn)g_phyFuns[464 / 4])(port, selector);
}

uint32_t pbus_debug_print(void)
{
    uint32_t first  = pbus_read(0, 1);
    uint32_t second = pbus_read(1, 1);
    uint32_t third  = pbus_read(4, 1);
    uint32_t fourth = pbus_read(4, 2);

    return (uint32_t)phy_printf("%x,%x,%x,%x\n",
                                (unsigned int)first, (unsigned int)second,
                                (unsigned int)third, (unsigned int)fourth);
}
