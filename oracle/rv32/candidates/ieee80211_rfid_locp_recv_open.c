/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *g_wifi_nvs;

int ieee80211_rfid_locp_recv_open(void)
{
    const uint8_t mode = g_wifi_nvs[0];

    return (mode == 0 || mode == 1 || mode == 4) ? -1 : 0;
}
