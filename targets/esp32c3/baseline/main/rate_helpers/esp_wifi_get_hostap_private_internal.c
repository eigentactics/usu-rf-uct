/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/vap.h"

void *esp_wifi_get_hostap_private_internal(void)
{
    const uint8_t *hostap = g_ic.ap_vif;
    void *private_data;
    if (hostap == NULL)
        return NULL;
    memcpy(&private_data,
           hostap + offsetof(struct net80211_vap, hostap_priv),
           sizeof private_data);
    return private_data;
}
