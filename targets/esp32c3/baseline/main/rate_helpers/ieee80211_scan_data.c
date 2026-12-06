/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Local static storage from ieee80211_scan.o (remaining globals are provided by
 * ieee80211_scan.o or globalized by build-wifi-archive.py via SCAN_STORAGE). */
uint8_t g_scan_chan_list[14] = {
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14
};
uint8_t passive_scan_send_probereq[8] = {0};
uint8_t s_ch[2] = {0};
