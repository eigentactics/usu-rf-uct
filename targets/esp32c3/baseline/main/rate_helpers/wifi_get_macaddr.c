/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "net80211/ic.h"

int wifi_get_macaddr(uint32_t interface, uint8_t *mac)
{
    if (interface > 1u || mac == NULL)
        return 0;
    memcpy(mac, interface == 0u ? g_ic.sta_mac : g_ic.ap_mac, 6u);
    return 1;
}
