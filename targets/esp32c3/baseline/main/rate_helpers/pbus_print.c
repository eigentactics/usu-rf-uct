/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern int phy_printf(const char *, ...);

typedef uint32_t (*pbus_read_fn)(uint32_t, uint32_t);

static uint32_t pbus_read(uint32_t block, uint32_t reg)
{
    return ((pbus_read_fn)g_phyFuns->pbus_rd)(block, reg);
}

uint32_t pbus_print(uint32_t value)
{
    phy_printf("%d,", (int32_t)value);

    uint32_t rx1 = pbus_read(0, 1);
    uint32_t rx2 = pbus_read(0, 2);
    phy_printf("rfrx:0x%x,0x%x;", rx1, rx2);

    uint32_t tx1 = pbus_read(4, 1);
    uint32_t tx2 = pbus_read(4, 2);
    uint32_t tx3 = pbus_read(5, 1);
    phy_printf("rftx:0x%x,0x%x,0x%x;", tx1, tx2, tx3);

    uint32_t bb1 = pbus_read(1, 1);
    uint32_t bb2 = pbus_read(1, 2);
    phy_printf("bb:0x%x,0x%x;", bb1, bb2);

    uint32_t dco1 = pbus_read(2, 1);
    uint32_t dco2 = pbus_read(3, 1);
    uint32_t dco3 = pbus_read(2, 2);
    uint32_t dco4 = pbus_read(3, 2);
    return (uint32_t)phy_printf("dco:%d,%d,%d,%d\n",
                                (int32_t)dco1, (int32_t)dco2,
                                (int32_t)dco3, (int32_t)dco4);
}
