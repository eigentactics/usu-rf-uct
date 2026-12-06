/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;

typedef void (*phy_call0)(void);
typedef void (*phy_call3)(uint32_t, uint32_t, uint32_t);
typedef void (*phy_call6)(uint32_t, uint32_t, uint32_t,
                          uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_measure)(uint32_t);

uint32_t test_phy_vdd33(uint32_t input)
{
    ((phy_call0)g_phyFuns[252 / 4])();
    ((phy_call0)g_phyFuns[468 / 4])();
    ((phy_call3)g_phyFuns[460 / 4])(4, 1, 2);
    ((phy_call6)g_phyFuns[444 / 4])(107, 0, 9, 7, 7, 1);

    uint32_t result = ((phy_measure)g_phyFuns[336 / 4])(input);

    ((phy_call6)g_phyFuns[444 / 4])(107, 0, 9, 7, 7, 0);
    ((phy_call0)g_phyFuns[472 / 4])();

    return result;
}
