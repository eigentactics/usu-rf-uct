/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/nvs.h"

/* ap_gtk_rekey sits at an even offset but retail reads it bytewise. */
uint16_t esp_wifi_ap_get_gtk_rekeying_config_internal(void)
{
    const uint8_t *p = (const uint8_t *)&g_wifi_nvs->ap_gtk_rekey;
    return (uint16_t)(p[0] | ((uint16_t)p[1] << 8));
}
