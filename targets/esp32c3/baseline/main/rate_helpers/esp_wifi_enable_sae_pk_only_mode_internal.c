/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void esp_wifi_enable_sae_pk_only_mode_internal(void)
{
    if (g_wifi_nvs->sta_trans_d != 0) {
        g_ic.transition_disable[0] = 1;
        g_ic.transition_disable[1] = 1;
    } else {
        wifi_log(1u, 4u, 4u, "Ignore transition_disable received");
    }
}
