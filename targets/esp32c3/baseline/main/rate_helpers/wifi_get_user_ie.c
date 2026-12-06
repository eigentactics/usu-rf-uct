/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

void *wifi_get_user_ie(uint32_t type)
{
    if (type > 4u)
        return NULL;
    return g_ic.user_ie[type];
}
