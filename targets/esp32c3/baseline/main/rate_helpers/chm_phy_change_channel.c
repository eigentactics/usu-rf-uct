/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void pm_wake_up(void);
extern void ic_mac_deinit(void);
extern void phy_change_channel(uint16_t, int, int, int);
extern void ic_mac_init(void);
extern void pm_wake_done(void);

void chm_phy_change_channel(uint16_t frequency, int mode)
{
    pm_wake_up();
    ic_mac_deinit();
    phy_change_channel(frequency, 1, 0, mode);
    ic_mac_init();
    pm_wake_done();
}
