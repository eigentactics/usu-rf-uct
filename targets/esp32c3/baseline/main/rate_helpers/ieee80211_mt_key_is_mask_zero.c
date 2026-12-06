/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

int ieee80211_mt_key_is_mask_zero(uint32_t index)
{
    return g_ic.mt_key_mask[index] == 0;
}
