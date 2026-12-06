/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

/* HT is refused for the internal pairwise cipher values 1, 7 and 8. */
int ieee80211_is_ht_cipher(void)
{
    const uint8_t cipher = g_ic.sta_security.pairwise_cipher;
    return cipher != 1 && cipher != 7 && cipher != 8;
}
