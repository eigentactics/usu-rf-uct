/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>
#include "core/wifi_menuconfig.h"
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"
#include "net80211/funcs.h"

/* g_ic and *g_wifi_nvs as bytes: this body reads multi-byte fields bytewise. */
extern uint8_t g_ic_bytes[] __asm__("g_ic");
extern uint8_t *g_wifi_nvs_bytes __asm__("g_wifi_nvs");
extern uint8_t wpa_crypto_funcs[52];

extern void wifi_log(int, int, int, const char *, ...);
extern uint8_t *wifi_nvs_get(void);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);
extern int wifi_nvs_compare_cfg_diff(uint32_t, const void *);
extern int map_wifi_config_sae_pwe_to_supp(uint32_t);
extern int wifi_pmk_is_valid(const uint8_t *);
extern int hexstr2bin(const char *, uint8_t *, size_t);
extern int ieee80211_regdomain_check_ap_channel(uint8_t);
extern uint8_t ieee80211_regdomain_ap_min_chan(uint32_t);
extern uint8_t ieee80211_regdomain_ap_max_chan(uint32_t);
extern int chm_get_band_from_chan(uint8_t);
extern const char *band2str(int);
extern int ieee80211_adjust_2nd_chan(void);
extern void wifi_set_default_ssid(void);
extern int wifi_softap_max_support_num(void);
extern void wDev_Set_Beacon_Int(uint32_t);
extern size_t strnlen(const char *, size_t);


typedef int (*pbkdf2_fn)(const char *, const uint8_t *, size_t, int,
                         uint8_t *, size_t);
typedef int (*ap_start_fn)(void);
typedef int (*ap_stop_fn)(void);

/* SoftAP auth modes below WIFI_AUTH_WPA3_ENT_192 that this firmware accepts. */
static const int8_t supported_auth[WIFI_AUTH_WPA3_ENT_192] = {
    [WIFI_AUTH_OPEN] = 1,
    [WIFI_AUTH_WPA_PSK] = 1,
    [WIFI_AUTH_WPA2_PSK] = 1,
    [WIFI_AUTH_WPA_WPA2_PSK] = 1,
    [WIFI_AUTH_WPA3_PSK] = 1,
    [WIFI_AUTH_WPA2_WPA3_PSK] = 1,
    [WIFI_AUTH_OWE] = 1,
};

static inline uint16_t get16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static inline uint32_t get32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static inline void put16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static inline void put32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

static inline uint32_t addr32(const void *p)
{
    return (uint32_t)(uintptr_t)p;
}

/* wpa_crypto_funcs +12: pbkdf2_sha1 (wpa_crypto_funcs_t, esp_wifi_crypto_types.h) */
static inline pbkdf2_fn get_pbkdf2(void)
{
    return (pbkdf2_fn)(uintptr_t)get32(wpa_crypto_funcs + 12);
}

/* Every SoftAP auth mode above WEP except OWE takes a passphrase. */
static inline bool uses_password(uint32_t auth)
{
    return auth > WIFI_AUTH_WEP && auth != WIFI_AUTH_OWE;
}

static inline bool is_sae_auth(uint32_t auth)
{
    return auth == WIFI_AUTH_WPA3_PSK || auth == WIFI_AUTH_WPA2_WPA3_PSK;
}

#define NVS_SET(key, value) do {                                      \
    int nvs_rc = wifi_nvs_set((key), (value), g_ic_bytes[offsetof(struct ieee80211com, storage)] == 0); \
    if (nvs_rc != 0)                                                  \
        return nvs_rc;                                                \
} while (0)

/*
 * arg is a struct wifi_ap_config and nvs the struct wifi_nvs cache
 * (net80211/config.h, net80211/nvs.h), both addressed as bytes so that this
 * body keeps its code; CFG(), NVS() and PMK_INFO() name each offset.
 */
#define CFG(f)          (cfg + offsetof(struct wifi_ap_config, f))
#define CFG_FLAGS       (cfg + WIFI_AP_CONFIG_FLAGS_OFFSET)
#define NVS(f)          (nvs + offsetof(struct wifi_nvs, f))
#define AP_SSID_BYTES   (NVS(ap_ssid) + offsetof(struct wifi_nvs_ssid, ssid))
#define PMK_INFO(f)     (NVS(ap_pmk_info) + offsetof(struct wifi_nvs_ap_pmk_info, f))
#define IC(f)           (g_ic_bytes + offsetof(struct ieee80211com, f))

/*
 * Auth modes whose pairwise cipher is forced to CCMP: WPA2_PSK, WPA3_PSK,
 * WPA2_WPA3_PSK (wifi_ap_config_t.authmode documentation) and OWE.
 */
#define CCMP_ONLY_AUTH_MODES ((1u << WIFI_AUTH_WPA2_PSK) | (1u << WIFI_AUTH_WPA3_PSK) | \
                              (1u << WIFI_AUTH_WPA2_WPA3_PSK) | (1u << WIFI_AUTH_OWE))

/* Bits of the byte at CFG_FLAGS. */
#define CFG_TRANSITION_DISABLE      0x1u
#define CFG_SAE_EXT                 0x2u
#define CFG_WPA3_COMPATIBLE_MODE    0x4u

int wifi_softap_set_config(void *arg)
{
    uint8_t mode = g_wifi_nvs_bytes[offsetof(struct wifi_nvs, opmode)];
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;
    if (mode != WIFI_MODE_AP && mode != WIFI_MODE_APSTA)
        return ESP_ERR_WIFI_MODE;

    uint8_t *cfg = arg;
    uint8_t *nvs = wifi_nvs_get();
    uint8_t pwe = (uint8_t)map_wifi_config_sae_pwe_to_supp(get32(CFG(sae_pwe_h2e)));
    uint32_t auth = get32(CFG(authmode));
    if (auth == WIFI_AUTH_DUMMY_1 || auth == WIFI_AUTH_DUMMY_2)
        put32(CFG(authmode), WIFI_AUTH_WPA3_PSK);

    auth = get32(CFG(authmode));
    if (auth == WIFI_AUTH_OWE && !(get32((const uint8_t *)&g_wifi_menuconfig.feature_caps) & WIFI_MENUCONFIG_OWE_SOFTAP)) {
        wifi_log(1, 2, 1, "Config option for OWE Softap is not set");
        return ESP_ERR_INVALID_ARG;
    }

    uint8_t *ssid = AP_SSID_BYTES;
    uint8_t *saved_ssid = PMK_INFO(ssid.ssid);
    uint8_t *password = NVS(ap_passwd);
    uint8_t *saved_password = PMK_INFO(password);
    uint8_t *pmk = PMK_INFO(pmk);
    bool rewrite = true;
    bool refresh_pmk = false;

    if (memcmp(ssid, CFG(ssid), 32) != 0 ||
        memcmp(saved_ssid, CFG(ssid), 32) != 0 ||
        memcmp(password, CFG(password), 64) != 0 ||
        memcmp(saved_password, CFG(password), 64) != 0) {
        refresh_pmk = true;
    } else if (auth != *NVS(ap_authmode)) {
        refresh_pmk = *NVS(ap_authmode) == WIFI_AUTH_OPEN &&
                      auth < WIFI_AUTH_WPA3_ENT_192 && supported_auth[auth];
    } else if (*NVS(ap_chan) == *CFG(channel) &&
               *NVS(ap_max_conn) == *CFG(max_connection) &&
               *NVS(ap_hidden) == *CFG(ssid_hidden) &&
               *NVS(ap_pmf_r) == *CFG(pmf_cfg.required) &&
               get16(NVS(bcn_interval)) == get16(CFG(beacon_interval)) &&
               *NVS(ap_sae_h2e) == pwe) {
        uint32_t flags = get32(CFG_FLAGS);
        if (*NVS(ap_trans_d) == (flags & CFG_TRANSITION_DISABLE) &&
            *NVS(ap_sae_ext) == ((flags >> 1) & 1u) &&
            get16(NVS(ap_gtk_rekey)) == get16(CFG(gtk_rekey_interval)) &&
            *NVS(ap_wpa3_com) == ((flags >> 2) & 1u)) {
            if (auth > WIFI_AUTH_WEP && !wifi_pmk_is_valid(pmk)) {
                rewrite = false;
            } else {
                struct {
                    uint32_t length;
                    uint8_t bytes[32];
                } comparison_ssid;
                uint8_t enabled = 1;
                comparison_ssid.length = (uint32_t)strnlen((const char *)CFG(ssid), 32);
                memcpy(comparison_ssid.bytes, CFG(ssid), 32);
                if (wifi_nvs_compare_cfg_diff(WIFI_NVS_ITEM_AP_SSID, &comparison_ssid) == 0 &&
                    wifi_nvs_compare_cfg_diff(WIFI_NVS_ITEM_AP_PMF_E, &enabled) == 0)
                    return 0;
            }
        }
    }

    if (is_sae_auth(get32(CFG(authmode))) || (*CFG_FLAGS & CFG_WPA3_COMPATIBLE_MODE)) {
        if (!(get32((const uint8_t *)&g_wifi_menuconfig.feature_caps) & WIFI_MENUCONFIG_WPA3_SAE) ||
            get32((const uint8_t *)(uintptr_t)get32(IC(wpa_cb)) +
                  offsetof(struct wpa_funcs, wpa3_hostap_handle_auth)) == 0) {
            wifi_log(1, 3, 1, "Invalid authmode ENABLE WPA3 and/or SOFTAP SAE support in config for WPA3_PSK authmode\n");
            return ESP_ERR_INVALID_ARG;
        }
        if (*CFG_FLAGS & CFG_WPA3_COMPATIBLE_MODE) {
            put32(CFG(authmode), WIFI_AUTH_WPA2_PSK);
            put32(CFG(pairwise_cipher), WIFI_CIPHER_TYPE_CCMP);
            if (pwe != 1)
                pwe = 2;
            wifi_log(1, 3, 3, "WPA3 compatible mode requires RSN as WPA2 and pairwise as CCMP128 and H2E enabled configuring it");
        }
    }

    auth = get32(CFG(authmode));
    if (auth >= WIFI_AUTH_WPA3_ENT_192 || !supported_auth[auth]) {
        wifi_log(1, 3, 1, "Invalid authmode %d configured for softAP\n", (int)auth);
        return ESP_ERR_INVALID_ARG;
    }

    *NVS(ap_authmode) = (uint8_t)auth;
    NVS_SET(WIFI_NVS_ITEM_AP_AUTHMODE, auth);
    *NVS(ap_owe_enabled) = get32(CFG(authmode)) == WIFI_AUTH_OWE;
    NVS_SET(WIFI_NVS_ITEM_AP_OWE_ENABLED, *NVS(ap_owe_enabled));
    if (!is_sae_auth(get32(CFG(authmode))) && !(*CFG_FLAGS & CFG_WPA3_COMPATIBLE_MODE))
        pwe = 4;
    *NVS(ap_sae_h2e) = pwe;
    NVS_SET(WIFI_NVS_ITEM_AP_SAE_H2E, pwe);

    bool raw_pmk = false;
    if (uses_password(get32(CFG(authmode)))) {
        const char *passphrase = (const char *)CFG(password);
        size_t length = strnlen(passphrase, 64);
        if (length < 8) {
            wifi_log(1, 2, 2, "password less than 8\n");
            return ESP_ERR_WIFI_PASSWORD;
        }
        if (length == 64) {
            if (hexstr2bin(passphrase, pmk, 32) == -1) {
                wifi_log(1, 2, 2, "password convert fail\n");
                return ESP_ERR_WIFI_PASSWORD;
            }
            raw_pmk = true;
        }
    }

    uint8_t channel = *CFG(channel);
    uint8_t fixed_channel = channel != 0;
    if (!fixed_channel) {
        channel = ieee80211_regdomain_ap_min_chan(1);
    } else if (!ieee80211_regdomain_check_ap_channel(channel)) {
        const uint8_t *sta = (const uint8_t *)(uintptr_t)get32(IC(sta_vif));
        const uint8_t *country_nvs = g_wifi_nvs_bytes;
        const uint8_t *node = sta
            ? (const uint8_t *)(uintptr_t)get32(sta + offsetof(struct net80211_vap, bss)) : NULL;
        if (node && get32(sta + offsetof(struct net80211_vap, state)) == NET80211_S_RUN) {
            channel = node[offsetof(struct net80211_node, chan)];
            int band = chm_get_band_from_chan(channel);
            if (!ieee80211_regdomain_check_ap_channel(channel)) {
                const struct wifi_country *country = ieee80211_regdomain_get_country();
                const char *band_name = band2str(band);
                wifi_log(1, 3, 1, "AP fallback to STA channel %d(%s) failed: not a valid AP channel in country code cc=%c%c.",
                         (unsigned)channel, band_name, country->cc[0], country->cc[1]);
                return ESP_ERR_INVALID_ARG;
            }

            uint8_t requested = *CFG(channel);
            const char *requested_band = band2str(chm_get_band_from_chan(requested));
            const char *actual_band = band2str(band);
            wifi_log(1, 3, 2, "Channel number %d(%s) is out of supported AP channel range, falling back to STA channel %d(%s)",
                     (unsigned)requested, requested_band,
                     (unsigned)channel, actual_band);
        } else if (chm_get_band_from_chan(*CFG(channel)) == 1) {
            uint8_t requested = *CFG(channel);
            uint8_t minimum = ieee80211_regdomain_ap_min_chan(1);
            uint8_t maximum = ieee80211_regdomain_ap_max_chan(1);
            wifi_log(1, 3, 1, "(2G)Channel number %d is out of range from %d to %d in country code cc=%c%c%c.",
                     (unsigned)requested, (unsigned)minimum, (unsigned)maximum,
                     country_nvs[offsetof(struct wifi_nvs, country.cc[0])],
                     country_nvs[offsetof(struct wifi_nvs, country.cc[1])],
                     country_nvs[offsetof(struct wifi_nvs, country.cc[2])]);
            return ESP_ERR_INVALID_ARG;
        }
    }

    *NVS(ap_chan) = channel;
    *NVS(ap_chanisset) = fixed_channel;
    NVS_SET(WIFI_NVS_ITEM_AP_CHANISSET, fixed_channel);
    NVS_SET(WIFI_NVS_ITEM_AP_CHAN, *NVS(ap_chan));
    (void)ieee80211_adjust_2nd_chan();

    if (get32(IC(ap_vif)) != 0) {
        ap_stop_fn stop = (ap_stop_fn)net80211_funcs->wifi_softap_stop;
        if (stop == NULL)
            return ESP_ERR_INVALID_ARG;
        (void)stop();
    }

    if (!rewrite) {
        pbkdf2_fn derive = get_pbkdf2();
        if (derive != NULL) {
            if (memcmp(ssid, saved_ssid, 32) != 0 ||
                memcmp(password, saved_password, 64) != 0) {
                put32(NVS(ap_pmk_info), get32(NVS(ap_ssid)));
                memcpy(saved_ssid, ssid, 32);
                memcpy(saved_password, password, 64);
            }
            derive((const char *)saved_password, saved_ssid,
                   get32(NVS(ap_pmk_info)), 4096, pmk, 32);
            NVS_SET(WIFI_NVS_ITEM_AP_PMK_INFO, addr32(NVS(ap_pmk_info)));
            int rc = wifi_nvs_commit();
            if (rc != 0)
                return rc;
        }
        if (get32(IC(ap_vif)) != 0) {
            ap_start_fn start =
                (ap_start_fn)net80211_funcs->wifi_softap_start;
            if (start == NULL)
                return ESP_ERR_INVALID_ARG;
            (void)start();
        }
        return 0;
    }

    const uint8_t *ssid_source = CFG(ssid);
    if (get16(CFG(ssid)) == 0xffffu) {
        wifi_set_default_ssid();
        ssid_source = g_wifi_nvs_bytes + offsetof(struct wifi_nvs, ap_ssid) +
                      offsetof(struct wifi_nvs_ssid, ssid);
    } else {
        uint32_t length = *CFG(ssid_len);
        if (length == 0)
            length = (uint32_t)strnlen((const char *)CFG(ssid), 32);
        put32(NVS(ap_ssid), length > 32 ? 32 : length);
    }
    memcpy(ssid, ssid_source, 32);
    NVS_SET(WIFI_NVS_ITEM_AP_SSID, addr32(NVS(ap_ssid)));

    memcpy(password, CFG(password), 64);
    *(NVS(ap_passwd) + 64) = 0;
    NVS_SET(WIFI_NVS_ITEM_AP_PASSWD, addr32(password));

    *NVS(ap_hidden) = *CFG(ssid_hidden) <= 1 ? *CFG(ssid_hidden) : 0;
    NVS_SET(WIFI_NVS_ITEM_AP_HIDDEN, *NVS(ap_hidden));

    uint8_t requested_clients = *CFG(max_connection);
    int max_clients = wifi_softap_max_support_num();
    if (max_clients < requested_clients) {
        *NVS(ap_max_conn) = (uint8_t)max_clients;
        wifi_log(1, 3, 2, "Affected by the ESP-NOW encrypt num, set the max connection num to %d", (unsigned)*NVS(ap_max_conn));
    } else {
        *NVS(ap_max_conn) = requested_clients;
    }
    NVS_SET(WIFI_NVS_ITEM_AP_MAX_CONN, *NVS(ap_max_conn));

    uint16_t beacon_interval = get16(CFG(beacon_interval));
    if (beacon_interval < 100 || beacon_interval > 60000)
        beacon_interval = 100;
    put16(NVS(bcn_interval), beacon_interval);
    NVS_SET(WIFI_NVS_ITEM_BCN_INTERVAL, beacon_interval);

    *NVS(ap_sae_ext) = get32(CFG(authmode)) == WIFI_AUTH_WPA3_PSK &&
                get32(CFG(pairwise_cipher)) == WIFI_CIPHER_TYPE_GCMP256 &&
                (get32((const uint8_t *)&g_wifi_menuconfig.feature_caps) & WIFI_MENUCONFIG_GCMP)
                ? (uint8_t)((get32(CFG_FLAGS) >> 1) & 1u) : 0;
    NVS_SET(WIFI_NVS_ITEM_AP_SAE_EXT, *NVS(ap_sae_ext));

    uint16_t value16 = get16(CFG(gtk_rekey_interval));
    put16(NVS(ap_gtk_rekey), value16);
    NVS_SET(WIFI_NVS_ITEM_AP_GTK_REKEY, value16);

    auth = get32(CFG(authmode));
    if (auth <= WIFI_AUTH_WEP) {
        *NVS(ap_p_cipher) = WIFI_CIPHER_TYPE_NONE;
    } else {
        if (auth <= WIFI_AUTH_OWE && ((CCMP_ONLY_AUTH_MODES >> auth) & 1u)) {
            *NVS(ap_p_cipher) = WIFI_CIPHER_TYPE_CCMP;
        } else {
            uint32_t cipher = get32(CFG(pairwise_cipher));
            *NVS(ap_p_cipher) = cipher >= WIFI_CIPHER_TYPE_TKIP &&
                                cipher <= WIFI_CIPHER_TYPE_TKIP_CCMP
                                ? (uint8_t)cipher : WIFI_CIPHER_TYPE_TKIP_CCMP;
        }
        if (auth == WIFI_AUTH_WPA3_PSK) {
            uint32_t cipher = get32(CFG(pairwise_cipher));
            if ((cipher == WIFI_CIPHER_TYPE_GCMP || cipher == WIFI_CIPHER_TYPE_GCMP256) &&
                (get32((const uint8_t *)&g_wifi_menuconfig.feature_caps) & WIFI_MENUCONFIG_GCMP))
                *NVS(ap_p_cipher) = (uint8_t)cipher;
        }
    }
    NVS_SET(WIFI_NVS_ITEM_AP_P_CIPHER, *NVS(ap_p_cipher));

    *NVS(ap_trans_d) = (uint8_t)(get32(CFG_FLAGS) & CFG_TRANSITION_DISABLE);
    NVS_SET(WIFI_NVS_ITEM_AP_TRANS_D, *NVS(ap_trans_d));
    *NVS(ap_wpa3_com) = (uint8_t)((get32(CFG_FLAGS) >> 2) & 1u);
    NVS_SET(WIFI_NVS_ITEM_AP_WPA3_COM, *NVS(ap_wpa3_com));
    *NVS(ap_ftm_r) = *CFG(ftm_responder);
    NVS_SET(WIFI_NVS_ITEM_AP_FTM_R, *NVS(ap_ftm_r));

    wDev_Set_Beacon_Int((get16(NVS(bcn_interval)) / 100u) * 102400u);

    if (uses_password(get32(CFG(authmode)))) {
        if (!wifi_pmk_is_valid(pmk))
            refresh_pmk = true;
        if (strnlen((const char *)password, 64) < 64 && refresh_pmk) {
            pbkdf2_fn derive = get_pbkdf2();
            if (derive != NULL) {
                memcpy(saved_ssid, ssid, 32);
                char *passphrase = memcpy(saved_password, password, 64);
                uint32_t length = get32(NVS(ap_ssid));
                put32(NVS(ap_pmk_info), length);
                derive(passphrase, saved_ssid, length, 4096, pmk, 32);
            }
        }
    }

    auth = get32(CFG(authmode));
    if (auth > WIFI_AUTH_WPA_PSK) {
        *NVS(ap_pmf_e) = 1;
        *NVS(ap_pmf_r) = *CFG(pmf_cfg.required);
        if (auth == WIFI_AUTH_WPA_WPA2_PSK && *NVS(ap_pmf_r) != 0) {
            *NVS(ap_pmf_r) = 0;
            wifi_log(1, 1, 2, "Cannot set PMF to required when in WIFI_AUTH_WPA_WPA2_PSK! Setting PMF to optional.");
        } else if ((auth == WIFI_AUTH_WPA3_PSK || auth == WIFI_AUTH_OWE) && *NVS(ap_pmf_r) == 0) {
            *NVS(ap_pmf_r) = 1;
            wifi_log(1, 1, 2, "Cannot set PMF to optional when in WIFI_AUTH_WPA3_PSK or WIFI_AUTH_OWE! Setting PMF to required.");
        }
    } else if (auth == WIFI_AUTH_OPEN) {
        *NVS(ap_pmf_e) = 0;
        *NVS(ap_pmf_r) = 0;
    }
    NVS_SET(WIFI_NVS_ITEM_AP_PMF_E, *NVS(ap_pmf_e));
    NVS_SET(WIFI_NVS_ITEM_AP_PMF_R, *NVS(ap_pmf_r));

    if (refresh_pmk || raw_pmk) {
        memcpy(saved_ssid, ssid, 32);
        memcpy(saved_password, password, 64);
        put32(NVS(ap_pmk_info), get32(NVS(ap_ssid)));
        NVS_SET(WIFI_NVS_ITEM_AP_PMK_INFO, addr32(NVS(ap_pmk_info)));
    }

    *IC(beacon_update_pending) = 1;
    *NVS(ap_csa_count) = *CFG(csa_count) != 0 ? *CFG(csa_count) : 3;
    NVS_SET(WIFI_NVS_ITEM_AP_CSA_COUNT, *NVS(ap_csa_count));
    *NVS(ap_dtim_period) = *CFG(dtim_period) != 0 ? *CFG(dtim_period) : 1;
    NVS_SET(WIFI_NVS_ITEM_AP_DTIM_PERIOD, *NVS(ap_dtim_period));

    value16 = get16(CFG(bss_max_idle_cfg.period));
    if (value16 != 0 && value16 < 10) {
        put16(NVS(ap_bssmaxidle), 10);
        wifi_log(1, 3, 2, "BSS Max idle period smaller than 10. Idle period changed to 10 (1000TUs)");
    } else {
        put16(NVS(ap_bssmaxidle), value16);
    }
    NVS_SET(WIFI_NVS_ITEM_AP_BSSMAXIDLE, get16(NVS(ap_bssmaxidle)));
    *NVS(ap_pro_keep_a) = get16(CFG(bss_max_idle_cfg.period)) != 0 ? *CFG(bss_max_idle_cfg.protected_keep_alive) : 0;
    NVS_SET(WIFI_NVS_ITEM_AP_PRO_KEEP_A, *NVS(ap_pro_keep_a));

    int rc = wifi_nvs_commit();
    if (rc != 0)
        return rc;
    if (get32(IC(ap_vif)) == 0)
        return 0;

    ap_start_fn start = (ap_start_fn)net80211_funcs->wifi_softap_start;
    return start != NULL ? start() : ESP_ERR_INVALID_ARG;
}

#undef IC
#undef PMK_INFO
#undef AP_SSID_BYTES
#undef NVS
#undef CFG_FLAGS
#undef CFG
#undef NVS_SET
