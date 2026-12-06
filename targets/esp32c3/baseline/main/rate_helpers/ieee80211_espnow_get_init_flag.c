/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

uint8_t ieee80211_espnow_get_init_flag(void)
{
    return g_ic.espnow_init_flag;
}
