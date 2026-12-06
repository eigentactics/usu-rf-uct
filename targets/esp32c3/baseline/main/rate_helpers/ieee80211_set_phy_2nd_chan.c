/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/nvs.h"

int ieee80211_set_phy_2nd_chan(uint8_t chan)
{
    g_wifi_nvs->ap_sndchan = chan;
    uint8_t *ap = g_ic.ap_vif;
    ap[323] = (chan == 1) ? 1 : 2; /* WIFI_SECOND_CHAN_ABOVE : _BELOW */
    g_ic.beacon_update_pending = 1;
    return 1;
}
