/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/config.h"
#include "net80211/funcs.h"

extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_pmk_is_valid(const uint8_t *);
extern int wifi_station_start(const uint8_t *);
extern void wifi_log(int, int, int, const char *, ...);

int _do_wifi_start(uint8_t mode)
{
    int result = 0;
    if (g_ic.ic_ready != 1)
        return 0;
    if ((mode & 0xfdu) == 1u) { /* WIFI_MODE_STA or WIFI_MODE_APSTA */
        const struct wifi_nvs *nvs = wifi_nvs_get();
        uint32_t ssid_len;
        memcpy(&ssid_len, nvs->sta_ssid, sizeof ssid_len);
        if (1u < ssid_len + 1u) {
            /* PMK of the current saved-AP record (see esp_wifi_sta_get_ap_info_prof_pmk_internal) */
            const uint8_t *pmk = &nvs->sta_apinfo[offsetof(struct wifi_nvs_saved_ap, pmk) +
                                                  sizeof(struct wifi_nvs_saved_ap) * nvs->sta_apsw[1]];
            g_ic.sta_security.reset_nvs_pmk = wifi_pmk_is_valid(pmk) == 0;
        }
        result = wifi_station_start(g_ic.sta_mac);
        if (result != 0)
            wifi_log(1, 2, 4, "sta start fail\n");
    }
    if (mode == 2 || mode == 3) { /* WIFI_MODE_AP, WIFI_MODE_APSTA */
        int (*start_ap)(void) =
            (int (*)(void))net80211_funcs->wifi_softap_start;
        result = start_ap ? start_ap() : 258;
        if (result != 0)
            wifi_log(1, 2, 4, "ap start fail\n");
    }
    return result;
}
