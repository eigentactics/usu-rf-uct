/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"

extern void ieee80211_phy_init(void *, uint8_t, uint32_t);
extern void ieee80211_ht_attach(void *);
extern void ieee80211_ht_deattach(void *);
extern void ieee80211_set_phy_bw(int, int, uint8_t);

void ieee80211_protocol_attach(void *ctx, uint8_t arg, uint32_t mode)
{
    if (ctx == NULL)
        return;
    ieee80211_phy_init(ctx, arg, mode);
    if (mode == 3u) {
        ieee80211_ht_attach(ctx);
        return;
    }
    ieee80211_ht_deattach(ctx);
    ieee80211_set_phy_bw(g_ic.sta_vif != ctx, 1, arg);
}
