/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void set_chanfreq(uint32_t, uint32_t);

uint32_t phy_change_channel(uint32_t arg0, uint32_t arg1,
                            uint32_t arg2, uint32_t arg3)
{
    (void)arg1;
    (void)arg2;
    set_chanfreq(arg0, arg3);
    return 0;
}
