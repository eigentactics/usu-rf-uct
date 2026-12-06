/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern uint8_t join_deny_flag;

int wifi_softap_toomany_deny(void)
{
    uint8_t mode = g_wifi_nvs->opmode;
    if (mode != WIFI_MODE_AP && mode != WIFI_MODE_APSTA)
        return 0;

    uint8_t flags = join_deny_flag;
    if ((flags & 1u) == 0u)
        return 0;

    join_deny_flag = (uint8_t)(flags | 2u);
    return 1;
}
