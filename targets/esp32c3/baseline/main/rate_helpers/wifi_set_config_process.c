/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"
#include "net80211/funcs.h"

extern uint8_t overwrite_save_ap_id_0;

extern void wifi_log(int, int, int, const char *, ...);
extern void cnx_clear_blacklist(void);
extern void cnx_remove_all_rc(void);
extern struct wifi_nvs *wifi_nvs_get(void);
extern int map_wifi_config_sae_pwe_to_supp(uint32_t);
extern int cnx_get_authtype_strength(uint8_t);
extern int sta_is_wpa3_enabled(void);
extern int wifi_pmk_is_valid(const uint8_t *);
extern int wifi_station_set_config_local_2(void *, uint8_t);
extern size_t strnlen(const char *, size_t);

typedef int (*softap_set_config_t)(void *, uint8_t);

static struct wifi_nvs_saved_ap *saved_ap(struct wifi_nvs *nvs, unsigned id)
{
    return (struct wifi_nvs_saved_ap *)(void *)nvs->sta_apinfo + id;
}

static int finish_config(int result)
{
    if (result != 0)
        return result;

    const struct wpa_funcs *wpa = g_ic.wpa_cb;
    if (wpa != NULL)
        wpa->wpa_config_done();

    return 0;
}

/* Whether the request repeats the stored station configuration. */
static int station_config_matches(const struct wifi_nvs *nvs,
                                  const struct wifi_sta_config *sta,
                                  int sae_pwe)
{
    const struct wifi_nvs_ssid *ssid = (const void *)nvs->sta_ssid;

    if (memcmp(ssid->ssid, sta->ssid, 32) != 0 ||
        memcmp(nvs->sta_pswd, sta->password, 64) != 0)
        return 0;

    uint8_t bssid_set = sta->bssid_set;
    if (bssid_set != 0 && memcmp(nvs->sta_bssid, sta->bssid, 6) != 0)
        return 0;

    return nvs->bssid_set == bssid_set &&
           (sta->channel == 0 || nvs->sta_chan == sta->channel) &&
           nvs->sta_scan_method == sta->scan_method &&
           nvs->sta_sort_method == sta->sort_method &&
           nvs->sta_minauth == sta->threshold.authmode &&
           nvs->sta_minrssi == sta->threshold.rssi &&
           nvs->sta_lis_intval == sta->listen_interval &&
           nvs->sta_pmf_e == sta->pmf_cfg.capable &&
           nvs->sta_pmf_r == sta->pmf_cfg.required &&
           nvs->sta_rrm_e == sta->rm_enabled &&
           nvs->sta_mbo_e == sta->mbo_enabled &&
           nvs->sta_ft == sta->ft_enabled &&
           nvs->sta_owe == sta->owe_enabled &&
           nvs->sta_trans_d == sta->transition_disable &&
           nvs->sta_bss_retry == sta->failure_retry_cnt &&
           nvs->sta_sae_h2e == (uint8_t)sae_pwe &&
           nvs->sta_sae_pk_mode == sta->sae_pk_mode &&
           memcmp(nvs->sta_sae_h2e_id, sta->sae_h2e_identifier,
                  SAE_H2E_IDENTIFIER_LEN) == 0 &&
           nvs->sta_wpa3_com_d == sta->disable_wpa3_compatible_mode &&
           nvs->sta_btm_e == sta->btm_enabled &&
           nvs->sta_maxbw2g == sta->max_bandwidth_negotiation_enabled_2g &&
           nvs->sta_maxbw5g == sta->max_bandwidth_negotiation_enabled_5g;
}

/* Whether a saved AP with the same SSID also has the same credentials. */
static int saved_credentials_match(const struct wifi_nvs *nvs,
                                   const struct wifi_sta_config *sta,
                                   const struct wifi_nvs_saved_ap *entry,
                                   int sae_pwe)
{
    return memcmp(entry->password, sta->password, 64) == 0 &&
           memcmp(nvs->sta_sae_h2e_id, sta->sae_h2e_identifier,
                  SAE_H2E_IDENTIFIER_LEN) == 0 &&
           nvs->sta_sae_h2e == (uint8_t)sae_pwe &&
           nvs->sta_sae_pk_mode == sta->sae_pk_mode &&
           nvs->sta_ft == sta->ft_enabled &&
           nvs->sta_owe == sta->owe_enabled;
}

int wifi_set_config_process(void *arg)
{
    struct wifi_set_config_req *request = arg;
    union wifi_config *cfg = &request->config;
    struct wifi_sta_config *sta_cfg = &cfg->sta;
    uint8_t iface = request->req.arg.u8;

    if (iface != WIFI_IF_STA) {
        if (iface != WIFI_IF_AP)
            return ESP_ERR_INVALID_ARG;

        softap_set_config_t set_softap =
            (softap_set_config_t)net80211_funcs->wifi_softap_set_config;
        if (set_softap == NULL)
            return ESP_ERR_INVALID_ARG;

        return finish_config(set_softap(cfg, g_ic.storage == 0));
    }

    struct net80211_vap *sta = net80211_sta_vap();
    if (sta != NULL && sta->connect_status == 1) {
        wifi_log(1, 11, 1, "sta is connecting, cannot set config");
        return ESP_ERR_WIFI_STATE;
    }

    cnx_clear_blacklist();

    if (g_ic.mesh_enabled != 0 && strnlen((const char *)sta_cfg->ssid, 32) == 0) {
        sta = net80211_sta_vap();
        if (sta != NULL && sta->state != NET80211_S_RUN) {
            cnx_remove_all_rc();
            memset(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(current_bss), 0,
                   sizeof(uint32_t));
        }
    }

    uint8_t mode = g_wifi_nvs->opmode;
    struct wifi_nvs *saved = wifi_nvs_get();
    if (mode != WIFI_MODE_STA && mode != WIFI_MODE_APSTA)
        return ESP_ERR_WIFI_MODE;

    (void)wifi_nvs_get();
    if (map_wifi_config_sae_pwe_to_supp(sta_cfg->sae_pwe_h2e) == -1) {
        wifi_log(1, 3, 1, "Config sae_pwe value is invalid , %d",
                 sta_cfg->sae_pwe_h2e);
        return ESP_ERR_INVALID_ARG;
    }

    if (sta_cfg->threshold.rssi >= 0)
        sta_cfg->threshold.rssi = -127;
    if (sta_cfg->listen_interval == 0)
        sta_cfg->listen_interval = 3;

    uint32_t auth = sta_cfg->threshold.authmode;
    if (auth > WIFI_AUTH_WPA_ENTERPRISE || auth == WIFI_AUTH_DUMMY_1 ||
        auth == WIFI_AUTH_DUMMY_2) {
        wifi_log(1, 3, 1, "Config authmode threshold is invalid or reserved, %d",
                 auth);
        return ESP_ERR_INVALID_ARG;
    }

    const char *password = (const char *)sta_cfg->password;
    if (strlen(password) > 7 && auth == WIFI_AUTH_OPEN) {
        wifi_log(1, 2, 2, "Password length matches WPA2 standards, authmode threshold changes from OPEN to WPA2");
        sta_cfg->threshold.authmode = WIFI_AUTH_WPA2_PSK;
    }

    if (sta_cfg->password[0] == 0) {
        auth = sta_cfg->threshold.authmode;
        if (auth != WIFI_AUTH_OPEN && auth != WIFI_AUTH_OWE &&
            auth != WIFI_AUTH_DPP)
            wifi_log(1, 2, 2, "Password length is zero, but authmode threshold is %d, making it impossible to connect to an AP with authmode OPEN",
                     auth);
    }

    if (sta_cfg->owe_enabled) {
        int warn = sta_cfg->password[0] != 0;
        if (!warn) {
            int strength = cnx_get_authtype_strength(
                (uint8_t)sta_cfg->threshold.authmode);
            int owe_strength = cnx_get_authtype_strength(WIFI_AUTH_OWE);
            warn = strength > owe_strength;
        }
        if (warn) {
            size_t len = strlen(password);
            wifi_log(1, 2, 2, "OWE is enabled, but authmode threshold is %d or password length is %d, making it impossible to connect to an AP with authmode OWE",
                     sta_cfg->threshold.authmode, len);
        }
    }

    /* MBO implies radio measurement and BSS transition management. */
    if (sta_cfg->mbo_enabled) {
        sta_cfg->rm_enabled = 1;
        sta_cfg->btm_enabled = 1;
    }
    if (sta_cfg->pmf_cfg.capable == 0)
        sta_cfg->pmf_cfg.capable = 1;

    if (sta_is_wpa3_enabled() == 0 && !sta_cfg->disable_wpa3_compatible_mode) {
        sta_cfg->disable_wpa3_compatible_mode = 1;
        wifi_log(1, 4, 4, "WPA3 Disabled for station, disabling wpa3 compatible mode");
    }

    struct wifi_nvs *current = wifi_nvs_get();
    int sae_pwe = map_wifi_config_sae_pwe_to_supp(sta_cfg->sae_pwe_h2e);
    int changed = !station_config_matches(current, sta_cfg, sae_pwe);
    if (changed) {
        g_ic.sta_owe_trans_disabled = 0;
        memset(g_ic.transition_disable, 0, sizeof g_ic.transition_disable);
    }

    size_t ssid_len = strnlen((const char *)sta_cfg->ssid, 32);
    for (uint8_t id = 0; id < WIFI_NVS_SAVED_AP_NUM; ++id) {
        const struct wifi_nvs_saved_ap *entry = saved_ap(saved, id);
        if (entry->ssid.len != ssid_len ||
            memcmp(entry->ssid.ssid, sta_cfg->ssid, ssid_len) != 0)
            continue;

        sae_pwe = map_wifi_config_sae_pwe_to_supp(sta_cfg->sae_pwe_h2e);
        if (saved_credentials_match(saved, sta_cfg, entry, sae_pwe)) {
            g_ic.use_supp_pmk_cache = 1;
            g_ic.sta_security.reset_nvs_pmk =
                (uint8_t)(wifi_pmk_is_valid(entry->pmk) == 0);
        } else {
            const struct wpa_funcs *wpa = g_ic.wpa_cb;
            void (*reload)(void) = wpa->wpa_config_reload;
            if (reload != NULL)
                reload();
            g_ic.sta_security.reset_nvs_pmk = 1;
            g_ic.use_supp_pmk_cache = 0;
        }

        if (changed)
            return finish_config(wifi_station_set_config_local_2(cfg, id));
        return finish_config(0);
    }

    g_ic.use_supp_pmk_cache = 0;
    g_ic.sta_security.reset_nvs_pmk = 1;

    for (uint8_t id = 0; id < WIFI_NVS_SAVED_AP_NUM; ++id) {
        uint32_t len = saved_ap(saved, id)->ssid.len;
        if (len == 0 || len == UINT32_MAX)
            return finish_config(wifi_station_set_config_local_2(cfg, id));
    }

    if (overwrite_save_ap_id_0 == WIFI_NVS_SAVED_AP_NUM)
        overwrite_save_ap_id_0 = 0;

    int result = wifi_station_set_config_local_2(cfg, overwrite_save_ap_id_0);
    ++overwrite_save_ap_id_0;
    return finish_config(result);
}
