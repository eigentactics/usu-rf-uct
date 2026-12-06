/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/frame.h"
#include "net80211/nvs.h"

uint8_t *ieee80211_add_xrates(uint8_t *out, const uint8_t *rates)
{
    const uint8_t rate_count = rates[0];

    if (rate_count <= 8)
        return out;

    const size_t extra_count = rate_count - 8;
    uint8_t *payload;

    out[0] = IEEE80211_ELEMID_XRATES;
    if (g_wifi_nvs->ap_sae_h2e == 1) { /* "ap.sae_h2e": also advertise the SAE H2E selector */
        out[1] = (uint8_t)(extra_count + 1);
        out[2] = 0xfb; /* basic BSS membership selector 123, SAE H2E */
        payload = out + 3;
    } else {
        out[1] = (uint8_t)extra_count;
        payload = out + 2;
    }

    memcpy(payload, rates + 9, extra_count);
    return payload + extra_count;
}
