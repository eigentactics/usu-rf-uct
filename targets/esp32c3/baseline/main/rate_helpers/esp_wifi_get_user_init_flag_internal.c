/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

int esp_wifi_get_user_init_flag_internal(void)
{
    return g_ic.init_state >= 2;
}
