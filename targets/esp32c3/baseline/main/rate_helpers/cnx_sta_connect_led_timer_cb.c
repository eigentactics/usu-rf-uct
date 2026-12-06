/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

void cnx_sta_connect_led_timer_cb(void)
{
    g_ic.connect_led_state = (uint8_t)((~g_ic.connect_led_state) & 1);
}
