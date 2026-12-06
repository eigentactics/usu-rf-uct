/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint32_t rtc_sar_read(uint32_t);

typedef void (*phy_void_fn)(void);
typedef void (*phy_config_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*phy_write_fn)(uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t, uint32_t);

uint32_t test_rtc_vdd33(uint32_t arg)
{
    ((phy_void_fn)g_phyFuns[468 / 4])();
    ((phy_config_fn)g_phyFuns[460 / 4])(4, 1, 2);
    ((phy_write_fn)g_phyFuns[444 / 4])(107, 0, 9, 7, 7, 1);

    uint32_t result = rtc_sar_read(arg);

    ((phy_write_fn)g_phyFuns[444 / 4])(107, 0, 9, 7, 7, 0);
    ((phy_void_fn)g_phyFuns[472 / 4])();

    return result;
}
