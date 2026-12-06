/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int phy_printf(const char *, ...);

void bt_bb_v2_version(void)
{
    phy_printf("libbtbb version: %s, %s, %s\n",
               "4b01bd6", "Apr 13 2026", "18:46:32");
}
