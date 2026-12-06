/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/action.h"

int ieee80211_is_action_category_robust(int category)
{
    if (category > IEEE80211_ACTION_STANDARD_MAX)
        return category != IEEE80211_ACTION_CAT_VENDOR;

    if (category <= IEEE80211_ACTION_CAT_BLOCK_ACK)
        return 1;

    return ((IEEE80211_ACTION_NONROBUST_MASK >> category) & 1u) == 0u;
}
