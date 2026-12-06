/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Shared IGTK state previously internal to ieee80211_supplicant.o. */
uint8_t s_sta_igtk[2][40];
uint8_t s_ap_igtk[2][40];
uint16_t s_sta_igtk_active_idx = 0xffffu;
uint16_t s_ap_igtk_active_idx = 0xffffu;
