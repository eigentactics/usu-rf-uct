/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/nvs.h"
#include "net80211/regdomain.h"

/*
 * Keep a stored country only when its 2.4 GHz channel range lies in 1..14
 * and its policy is AUTO or MANUAL; otherwise reset it to "01" (world
 * safe mode), channels 1..11, 20 dBm, WIFI_COUNTRY_POLICY_AUTO.
 */
int wifi_nvs_validate_country(void)
{
    struct wifi_country *const country = &g_wifi_nvs->country;
    uint8_t *const bytes = (uint8_t *)country;

    if ((uint8_t)(country->schan - 1) <= 13 &&
        (uint8_t)(country->nchan - 1) <= 13) {
        /* Retail reads the policy word bytewise. */
        const uint32_t policy = (uint32_t)bytes[8] |
                                ((uint32_t)bytes[9] << 8) |
                                ((uint32_t)bytes[10] << 16) |
                                ((uint32_t)bytes[11] << 24);
        if (policy <= WIFI_COUNTRY_POLICY_MANUAL)
            return 0;
    }

    country->cc[0] = '0';
    country->cc[1] = '1';
    country->cc[2] = ' ';
    country->schan = 1;
    country->nchan = 11;
    country->max_tx_power = 20;
    bytes[8] = 0;
    bytes[9] = 0;
    bytes[10] = 0;
    bytes[11] = 0;

    return 0;
}
