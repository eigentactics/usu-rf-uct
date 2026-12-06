/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"
#include "net80211/funcs.h"

extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);
extern void wifi_log(int, int, int, const char *, ...);

static int ap_is_active(void)
{
    return g_ic.ap_vif != 0;
}

/* WPA3_PSK, WPA2_WPA3_PSK and OWE in the public wifi_auth_mode_t. */
static int auth_requires_pmf(uint8_t auth)
{
    return auth == WIFI_AUTH_WPA3_PSK || auth == WIFI_AUTH_WPA2_WPA3_PSK ||
           auth == WIFI_AUTH_OWE;
}

/* arg.u8 is the wifi_interface_t. */
int wifi_disable_pmf_config_process(void *arg)
{
    const uint8_t iface = ((const struct wifi_ioctl_req *)arg)->arg.u8;
    struct wifi_nvs *nvs = wifi_nvs_get();
    uint8_t persist;
    int rc;

    switch (iface) {
    case WIFI_IF_STA: {
        const struct wifi_nvs *global_nvs = g_wifi_nvs;
        const uint8_t auth = global_nvs->sta_minauth;

        if (auth_requires_pmf(auth) ||
            (auth > WIFI_AUTH_WPA_PSK && global_nvs->sta_wpa3_com_d == 0)) {
            wifi_log(1, 2, 1, "PMF cannot be disabled for STA when authmode threshold is WPA3, WPA2/WPA3(mixed mode), OWE or WPA3 compatible mode is enabled");
            return ESP_ERR_INVALID_ARG;
        }

        persist = (g_ic.storage == 0);
        nvs->sta_pmf_e = 0;
        rc = wifi_nvs_set(WIFI_NVS_ITEM_STA_PMF_E, 0, persist);
        if (rc != 0)
            return rc;

        persist = (g_ic.storage == 0);
        nvs->sta_pmf_r = 0;
        rc = wifi_nvs_set(WIFI_NVS_ITEM_STA_PMF_R, 0, persist);
        if (rc != 0)
            return rc;

        rc = wifi_nvs_commit();
        if (rc != 0)
            return rc;

        wifi_log(1, 2, 3, "Disabled PMF config for STA");
        return 0;
    }

    case WIFI_IF_AP:
        if (auth_requires_pmf(nvs->ap_authmode) || g_wifi_nvs->ap_wpa3_com != 0) {
            wifi_log(1, 2, 1, "PMF cannot be disabled for softAP when authmode is WPA3, WPA2/WPA3(mixed mode), OWE or WPA3_COMPATIBLE_MODE");
            return ESP_ERR_INVALID_ARG;
        }

        if (ap_is_active()) {
            void (*softap_stop)(void *) =
                (void (*)(void *))net80211_funcs->wifi_softap_stop;
            if (softap_stop == 0)
                return ESP_ERR_INVALID_ARG;
            softap_stop(nvs);
        }

        persist = (g_ic.storage == 0);
        nvs->ap_pmf_e = 0;
        rc = wifi_nvs_set(WIFI_NVS_ITEM_AP_PMF_E, 0, persist);
        if (rc != 0)
            return rc;

        persist = (g_ic.storage == 0);
        nvs->ap_pmf_r = 0;
        rc = wifi_nvs_set(WIFI_NVS_ITEM_AP_PMF_R, 0, persist);
        if (rc != 0)
            return rc;

        rc = wifi_nvs_commit();
        if (rc != 0)
            return rc;

        wifi_log(1, 2, 3, "Disabled PMF config for SoftAP");

        if (ap_is_active()) {
            int (*softap_start)(void) =
                (int (*)(void))net80211_funcs->wifi_softap_start;
            if (softap_start == 0)
                return ESP_ERR_INVALID_ARG;
            return softap_start();
        }
        return 0;

    default:
        return -1;
    }
}
