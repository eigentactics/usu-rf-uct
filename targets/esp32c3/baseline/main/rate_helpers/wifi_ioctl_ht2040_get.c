/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

int wifi_ioctl_ht2040_get(uint8_t *out)
{
    *out = (uint8_t)(g_ic.ht2040_flags &
                     NET80211_IC_HT2040_COEX_ENABLED);
    return 0;
}
