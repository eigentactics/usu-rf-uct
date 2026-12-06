/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/regdomain.h"

/* Last channel the SoftAP may use; 0 when the country has no channels. */
uint8_t ieee80211_regdomain_ap_max_chan(uint32_t arg)
{
    (void)arg;
    const struct wifi_country *country = ieee80211_regdomain_get_country();
    uint8_t first = country->schan;
    uint8_t count = country->nchan;

    if ((first | count) == 0)
        return 0;
    return (uint8_t)(first + count - 1);
}
