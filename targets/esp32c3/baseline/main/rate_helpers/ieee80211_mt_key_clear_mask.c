/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

void ieee80211_mt_key_clear_mask(uint32_t index, uint32_t bit)
{
    g_ic.mt_key_mask[index] &= ~(UINT32_C(1) << (bit & 31u));
}
