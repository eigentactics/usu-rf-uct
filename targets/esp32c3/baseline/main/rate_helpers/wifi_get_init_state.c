/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int s_wifi_init_state;

int wifi_get_init_state(void)
{
    return s_wifi_init_state;
}
