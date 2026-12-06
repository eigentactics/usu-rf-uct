/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"

extern uint32_t chm_get_snd_chan_mode(uint8_t);
extern int wifi_nvs_set(uint8_t, uintptr_t, uint8_t);

#define WIFI_NVS_IDX_AP_SNDCHAN 33   /* "ap.sndchan" (wifi_nvs_cfg_init) */

/*
 * Make the SoftAP secondary channel (1 above, 2 below) one that
 * chm_get_snd_chan_mode() allows for ap_chan, then store it.
 */
int ieee80211_adjust_2nd_chan(void)
{
    uint32_t mode = chm_get_snd_chan_mode(g_wifi_nvs->ap_chan);
    struct wifi_nvs *nvs = g_wifi_nvs;
    uint8_t secondary = nvs->ap_sndchan;

    if (secondary == 1 && (mode & 1u) == 0)
        nvs->ap_sndchan = 2;
    else if (secondary == 2 && (mode & 2u) == 0)
        nvs->ap_sndchan = 1;

    uint8_t flag = (g_ic.storage == 0);
    return wifi_nvs_set(WIFI_NVS_IDX_AP_SNDCHAN, (uintptr_t)nvs->ap_sndchan, flag);
}
