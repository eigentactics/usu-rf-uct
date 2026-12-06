/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

uint16_t esp_wifi_get_spp_attrubute_internal(uint32_t selector)
{
    if (selector > 1u)
        return 0;
    return g_ic.spp_attr[selector];
}
