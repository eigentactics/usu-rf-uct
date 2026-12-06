/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_bb_v2_version(void);
extern int phy_printf(const char *, ...);

uint32_t bt_version_print(void)
{
    bt_bb_v2_version();
    return (uint32_t)phy_printf("LE autotest version: %s, %s, %s\n",
                                "8f9aa17", "Apr 13 2026", "18:46:29");
}
