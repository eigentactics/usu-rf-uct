/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/nvs.h"

extern uint8_t *wifi_get_he_dcm_constellation_nvs __asm__("g_wifi_nvs");

uint8_t ieee80211_get_nvs_he_dcm_max_constellation_tx(void)
{
    return wifi_get_he_dcm_constellation_nvs[
        offsetof(struct wifi_nvs, sta_he_dcm_c_tx)];
}
