/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/config.h"
#include "net80211/nvs.h"

/*
 * "sta.apinfo" holds five 140-byte saved-AP records; sta_apsw[1] selects the
 * current one, whose PMK is at +107.
 */
uint8_t *esp_wifi_sta_get_ap_info_prof_pmk_internal(void)
{
    struct wifi_nvs *nvs = g_wifi_nvs;
    return &nvs->sta_apinfo[
        offsetof(struct wifi_nvs_saved_ap, pmk) +
        sizeof(struct wifi_nvs_saved_ap) * nvs->sta_apsw[1]];
}
