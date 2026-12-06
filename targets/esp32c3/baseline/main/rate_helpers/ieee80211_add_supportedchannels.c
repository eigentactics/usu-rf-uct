/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/nvs.h"
extern int chm_get_current_band(void);

uint8_t *ieee80211_add_supportedchannels(uint8_t *element)
{
    /* Capture the NVS pointer before writing the header or calling out. */
    const struct wifi_nvs *nvs = g_wifi_nvs;

    element[0] = IEEE80211_ELEMID_SUPPCHAN;
    element[1] = 0;

    if (chm_get_current_band() == 1) {
        element[2] = nvs->country.schan;  /* first channel */
        element[3] = nvs->country.nchan;  /* number of channels */
        element[1] = (uint8_t)(element[1] + 2);
    }

    return element + (element[1] + 2);
}
