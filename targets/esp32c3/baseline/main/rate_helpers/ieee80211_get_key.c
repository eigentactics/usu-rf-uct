/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

void *ieee80211_get_key(uint32_t index)
{
    if (index > 24u)
        return NULL;
    return g_ic.keys[index];
}
