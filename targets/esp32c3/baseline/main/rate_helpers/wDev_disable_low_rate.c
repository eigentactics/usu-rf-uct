/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void hal_mac_disable_low_rate(void);

void wDev_disable_low_rate(void)
{
    hal_mac_disable_low_rate();
}
