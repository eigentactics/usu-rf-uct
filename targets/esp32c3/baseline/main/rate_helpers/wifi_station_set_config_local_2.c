/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"

/* g_ic as bytes, for g_ic.rmac_cache_valid[ap_id] indexed as the original did. */
extern uint8_t g_ic_bytes[] __asm__("g_ic");

extern uint8_t *wifi_nvs_get(void);  /* struct wifi_nvs */
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);
extern int map_wifi_config_sae_pwe_to_supp(uint32_t);
extern void wifi_log(int, int, int, const char *, ...);
extern size_t strnlen(const char *, size_t);

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_le16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static void store_le32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

/*
 * cfg is a struct wifi_sta_config and the NVS cache a struct wifi_nvs
 * (net80211/config.h, net80211/nvs.h). Both are addressed as bytes and the
 * multi-byte fields are read bytewise, which keeps this body's code
 * unchanged; CFG(), NVS() and SLOT() name each offset.
 */
#define CFG(f)  (c + offsetof(struct wifi_sta_config, f))
#define NVS(f)  (nvs + offsetof(struct wifi_nvs, f))
#define SLOT(f) (slot + offsetof(struct wifi_nvs, sta_apinfo) + \
                 offsetof(struct wifi_nvs_saved_ap, f))

/* Bit numbers within the config flag words (net80211/config.h). */
#define CFG_FLAGS               (c + WIFI_STA_CONFIG_FLAGS_OFFSET)
#define CFG_FLAGS_HI            (CFG_FLAGS + 2)
#define CFG_FLAGS2              (c + WIFI_STA_CONFIG_FLAGS2_OFFSET)
#define CFG_RM_ENABLED          16
#define CFG_BTM_ENABLED         17
#define CFG_MBO_ENABLED         18
#define CFG_FT_ENABLED          19
#define CFG_OWE_ENABLED         20
#define CFG_TRANSITION_DISABLE  21
#define CFG_DISABLE_WPA3_COMPAT 22
#define CFG_MAX_BW_2G           21  /* in CFG_FLAGS2 */
#define CFG_MAX_BW_5G           22  /* in CFG_FLAGS2 */

int wifi_station_set_config_local_2(void *cfg, uint8_t ap_id)
{
    uint8_t *c = cfg;
    uint8_t *nvs = wifi_nvs_get();
    uint8_t *ssid = NVS(sta_ssid) + offsetof(struct wifi_nvs_ssid, ssid);
    uint8_t *password = NVS(sta_pswd);
    size_t ssid_len = strnlen((const char *)c, 32);
    uint32_t v;
    int rc;

#define NVS_SET(key, value)                                             \
    do {                                                                \
        rc = wifi_nvs_set((key), (uint32_t)(value), g_ic.storage == 0); \
        if (rc != 0)                                                    \
            return rc;                                                  \
    } while (0)

    if (ssid_len > 32)
        ssid_len = 32;
    store_le32(NVS(sta_ssid), (uint32_t)ssid_len);
    memcpy(ssid, CFG(ssid), 32);
    memcpy(password, CFG(password), 64);
    password[64] = 0;
    NVS_SET(WIFI_NVS_ITEM_STA_SSID, (uintptr_t)NVS(sta_ssid));
    NVS_SET(WIFI_NVS_ITEM_STA_PSWD, (uintptr_t)password);

    if (*CFG(bssid_set) != 0) {
        *NVS(bssid_set) = 1;
        memcpy(NVS(sta_bssid), CFG(bssid), 6);
        NVS_SET(WIFI_NVS_ITEM_BSSID_SET, 1);
        NVS_SET(WIFI_NVS_ITEM_STA_BSSID, (uintptr_t)NVS(sta_bssid));
    } else {
        *NVS(bssid_set) = 0;
        NVS_SET(WIFI_NVS_ITEM_BSSID_SET, 0);
    }

    v = load_le16(CFG(listen_interval));
    store_le16(NVS(sta_lis_intval), (uint16_t)v);
    NVS_SET(WIFI_NVS_ITEM_STA_LIS_INTVAL, v);

    v = *CFG(channel);
    *NVS(sta_chan) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_CHAN, v);

    v = load_le32(CFG(scan_method)) != 0;
    *NVS(sta_scan_method) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_SCAN_METHOD, v);

    v = load_le32(CFG(sort_method)) != 0;
    *NVS(sta_sort_method) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_SORT_METHOD, v);

    v = (uint32_t)(int32_t)(int8_t)*CFG(threshold.rssi);
    *NVS(sta_minrssi) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_MINRSSI, v);

    if ((load_le16(CFG_FLAGS_HI) & (1u << (CFG_OWE_ENABLED - 16))) == 0 &&
        load_le32(CFG(threshold.authmode)) == WIFI_AUTH_OWE)
        wifi_log(1, 2, 2, "OWE is not enabled but threshold is set as WIFI_AUTH_OWE");

    v = load_le32(CFG(threshold.authmode));
    if (v == WIFI_AUTH_DUMMY_1 || v == WIFI_AUTH_DUMMY_2) {
        v = WIFI_AUTH_WPA3_PSK;
        store_le32(CFG(threshold.authmode), v);
    }
    v = (uint8_t)v;
    *NVS(sta_minauth) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_MINAUTH, v);

    NVS(sta_apsw)[1] = ap_id;
    NVS_SET(WIFI_NVS_ITEM_STA_APSW, (uintptr_t)NVS(sta_apsw));

    *NVS(sta_pmf_e) = 1;
    NVS_SET(WIFI_NVS_ITEM_STA_PMF_E, 1);

    v = *CFG(pmf_cfg.required);
    *NVS(sta_pmf_r) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_PMF_R, v);

    v = load_le16(CFG_FLAGS_HI) & (1u << (CFG_RM_ENABLED - 16));
    *NVS(sta_rrm_e) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_RRM_E, v);

    v = (load_le32(CFG_FLAGS) >> CFG_BTM_ENABLED) & 1u;
    *NVS(sta_btm_e) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_BTM_E, v);

    v = (load_le32(CFG_FLAGS) >> CFG_MBO_ENABLED) & 1u;
    *NVS(sta_mbo_e) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_MBO_E, v);

    v = (load_le32(CFG_FLAGS) >> CFG_FT_ENABLED) & 1u;
    *NVS(sta_ft) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_FT, v);

    if ((load_le32((const uint8_t *)&g_wifi_menuconfig.feature_caps) & WIFI_MENUCONFIG_WPA3_OWE_STA) != 0) {
        v = (load_le32(CFG_FLAGS) >> CFG_OWE_ENABLED) & 1u;
        *NVS(sta_owe) = (uint8_t)v;
        NVS_SET(WIFI_NVS_ITEM_STA_OWE, v);
    } else if ((load_le16(CFG_FLAGS_HI) & (1u << (CFG_OWE_ENABLED - 16))) != 0) {
        wifi_log(1, 2, 2, "owe_enabled ignored: CONFIG_ESP_WIFI_ENABLE_WPA3_OWE_STA not set in menuconfig");
    }

    v = *CFG(failure_retry_cnt);
    *NVS(sta_bss_retry) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_BSS_RETRY, v);

    v = (load_le32(CFG_FLAGS) >> CFG_TRANSITION_DISABLE) & 1u;
    *NVS(sta_trans_d) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_TRANS_D, v);

    v = (load_le32(CFG_FLAGS) >> CFG_DISABLE_WPA3_COMPAT) & 1u;
    *NVS(sta_wpa3_com_d) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_WPA3_COM_D, v);

    v = (uint8_t)map_wifi_config_sae_pwe_to_supp(load_le32(CFG(sae_pwe_h2e)));
    *NVS(sta_sae_h2e) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_SAE_H2E, v);

    v = (uint8_t)load_le32(CFG(sae_pk_mode));
    *NVS(sta_sae_pk_mode) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_SAE_PK_MODE, v);

    void *identifier = memcpy(NVS(sta_sae_h2e_id), CFG(sae_h2e_identifier),
                              SAE_H2E_IDENTIFIER_LEN);
    NVS_SET(WIFI_NVS_ITEM_STA_SAE_H2E_ID, (uintptr_t)identifier);

    /* Copy the credentials into saved-AP record ap_id ("sta.apinfo"). */
    uint8_t *slot = nvs + (size_t)ap_id * sizeof(struct wifi_nvs_saved_ap);
    int32_t old_len = (int32_t)load_le32(SLOT(ssid.len));
    if (old_len > 0 &&
        ((uint32_t)old_len != load_le32(NVS(sta_ssid)) ||
         memcmp(SLOT(ssid.ssid), ssid, (size_t)old_len) != 0)) {
        g_ic_bytes[offsetof(struct ieee80211com, rmac_cache_valid) + ap_id] = 0;
        wifi_log(1, 2, 4, "Invalidating rmac at slot %d (SSID changed)", (unsigned)ap_id);
    }

    memcpy(SLOT(ssid.ssid), ssid, 32);
    store_le32(SLOT(ssid.len), load_le32(NVS(sta_ssid)));
    memcpy(SLOT(password), password, 64);

    if (*NVS(bssid_set) != 0) {
        *SLOT(bssid_set) = 1;
        memcpy(SLOT(bssid), NVS(sta_bssid), 6);
    } else {
        *SLOT(bssid_set) = 0;
    }

    if (g_ic.sta_security.reset_nvs_pmk == 1)
        memset(SLOT(pmk), 255, 32);

    NVS_SET(WIFI_NVS_ITEM_STA_APINFO, (uintptr_t)NVS(sta_apinfo));

    v = (load_le32(CFG_FLAGS2) >> CFG_MAX_BW_2G) & 1u;
    *NVS(sta_maxbw2g) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_MAXBW2G, v);

    v = (load_le32(CFG_FLAGS2) >> CFG_MAX_BW_5G) & 1u;
    *NVS(sta_maxbw5g) = (uint8_t)v;
    NVS_SET(WIFI_NVS_ITEM_STA_MAXBW5G, v);

#undef NVS_SET

    return wifi_nvs_commit();
}
