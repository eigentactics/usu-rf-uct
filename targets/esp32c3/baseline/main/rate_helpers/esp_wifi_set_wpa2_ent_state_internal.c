/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

int esp_wifi_set_wpa2_ent_state_internal(uint32_t state)
{
    g_ic.wpa2_ent_state = state;
    return 0;
}
