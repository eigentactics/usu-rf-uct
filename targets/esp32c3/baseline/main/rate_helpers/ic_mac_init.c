/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int hal_mac_init(void);

int ic_mac_init(void)
{
    (void)hal_mac_init();
    return 0;
}
