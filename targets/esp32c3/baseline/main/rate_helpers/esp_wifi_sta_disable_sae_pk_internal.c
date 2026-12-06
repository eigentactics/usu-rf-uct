/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

void esp_wifi_sta_disable_sae_pk_internal(void)
{
    g_ic.sae_pk = 0;
}
