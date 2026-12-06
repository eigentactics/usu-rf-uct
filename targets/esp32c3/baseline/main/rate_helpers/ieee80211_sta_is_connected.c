/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_sta_connected_flag;

int ieee80211_sta_is_connected(void)
{
    return g_sta_connected_flag == 1;
}
