/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

void ieee80211_espnow_set_init_flag(uint8_t flag)
{
    g_ic.espnow_init_flag = flag;
}
