/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/ic.h"

uint8_t *ieee80211_add_csa(uint8_t *buf)
{
    buf[0] = IEEE80211_ELEMID_CSA;
    buf[1] = sizeof(struct net80211_csa_ie) - 2;
    buf[2] = IEEE80211_CSA_MODE_QUIET;
    buf[3] = g_ic.csa_new_chan;
    buf[4] = g_ic.csa_count;

    return buf + sizeof(struct net80211_csa_ie);
}
