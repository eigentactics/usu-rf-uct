/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/dynamic_cs.h"
#include "net80211/ic.h"

extern void set_rx_sense(int32_t);

void reset_cs_thres(void)
{
    if (g_ic.dynamic_cs_enabled == 0)
        return;

    g_dynamic_cs[NET80211_DYNAMIC_CS_AVERAGE] = 0;
    g_dynamic_cs[NET80211_DYNAMIC_CS_CURRENT] =
        (uint8_t)NET80211_DYNAMIC_CS_DEFAULT_LOWER;
    set_rx_sense(NET80211_DYNAMIC_CS_DEFAULT_LOWER);
}
