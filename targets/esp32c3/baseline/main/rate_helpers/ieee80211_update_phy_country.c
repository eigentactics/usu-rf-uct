/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/regdomain.h"

/* Pass the country in force to the PHY once Wi-Fi has started. */
int ieee80211_update_phy_country(void)
{
    if (g_ic.init_state > 1u) {
        struct wifi_country *country = ieee80211_regdomain_get_country();
        g_osi_funcs_p->_phy_update_country_info(country->cc);
    }
    return 0;
}
