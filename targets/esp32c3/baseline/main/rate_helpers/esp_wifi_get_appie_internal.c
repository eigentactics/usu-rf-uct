/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

void *esp_wifi_get_appie_internal(uint32_t index)
{
    if (index > 10u)
        return (void *)0;
    return g_ic.appie[index];
}
