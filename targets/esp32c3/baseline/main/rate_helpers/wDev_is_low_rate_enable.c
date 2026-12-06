/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int hal_mac_is_low_rate_enabled(void);

int wDev_is_low_rate_enable(void)
{
    return hal_mac_is_low_rate_enabled();
}
