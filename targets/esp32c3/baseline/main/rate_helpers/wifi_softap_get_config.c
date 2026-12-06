/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/config.h"
#include "net80211/nvs.h"

extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);
extern uint8_t *wifi_nvs_get(void);
extern void wifi_set_default_ssid(void);
extern int ieee80211_regdomain_check_ap_channel(uint8_t);
extern uint8_t ieee80211_regdomain_ap_min_chan(uint32_t);
extern int wifi_softap_max_support_num(void);

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_le16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

int wifi_softap_get_config(void *config)
{
    uint8_t *out = config;
    uint8_t *nvs;
    uint32_t ssid_len;
    uint16_t beacon_interval;
    uint8_t max_connections;
    uint8_t value;
    uint8_t flags;

    if (out == 0)
        return 258;

    wifi_api_lock();
    nvs = wifi_nvs_get();
    if (nvs == 0) {
        wifi_api_unlock();
        return 0x3008;
    }

    store_le32(out + offsetof(struct wifi_ap_config, authmode),
               nvs[offsetof(struct wifi_nvs, ap_authmode)]);
    ssid_len = load_le32(nvs + offsetof(struct wifi_nvs, ap_ssid));
    if (ssid_len + 1u <= 1u)
        wifi_set_default_ssid();

    memcpy(out + offsetof(struct wifi_ap_config, ssid),
           nvs + offsetof(struct wifi_nvs, ap_ssid) + sizeof(uint32_t),
           sizeof(((struct wifi_ap_config *)0)->ssid));
    memcpy(out + offsetof(struct wifi_ap_config, password),
           nvs + offsetof(struct wifi_nvs, ap_passwd),
           sizeof(((struct wifi_ap_config *)0)->password));

    store_le16(out + offsetof(struct wifi_ap_config, gtk_rekey_interval),
               load_le16(nvs + offsetof(struct wifi_nvs, ap_gtk_rekey)));
    out[WIFI_AP_CONFIG_FLAGS_OFFSET] =
        (uint8_t)((out[WIFI_AP_CONFIG_FLAGS_OFFSET] & 0xfdu) |
                  ((nvs[offsetof(struct wifi_nvs, ap_sae_ext)] & 1u) << 1));

    ssid_len = load_le32(nvs + offsetof(struct wifi_nvs, ap_ssid));
    out[offsetof(struct wifi_ap_config, ssid_len)] =
        (uint8_t)(ssid_len - 1u <= 31u ? ssid_len : 0u);
    if (ieee80211_regdomain_check_ap_channel(
            nvs[offsetof(struct wifi_nvs, ap_chan)]) != 0)
        out[offsetof(struct wifi_ap_config, channel)] =
            nvs[offsetof(struct wifi_nvs, ap_chan)];
    else
        out[offsetof(struct wifi_ap_config, channel)] =
            ieee80211_regdomain_ap_min_chan(1u);

    value = nvs[offsetof(struct wifi_nvs, ap_hidden)];
    out[offsetof(struct wifi_ap_config, ssid_hidden)] =
        value <= 1u ? value : 0;
    max_connections = nvs[offsetof(struct wifi_nvs, ap_max_conn)];
    if (wifi_softap_max_support_num() < (int)max_connections)
        out[offsetof(struct wifi_ap_config, max_connection)] =
            (uint8_t)wifi_softap_max_support_num();
    else
        out[offsetof(struct wifi_ap_config, max_connection)] =
            nvs[offsetof(struct wifi_nvs, ap_max_conn)];

    beacon_interval = load_le16(nvs + offsetof(struct wifi_nvs, bcn_interval));
    if ((uint16_t)(beacon_interval - 100u) > 0xe9fcu)
        beacon_interval = 100;
    store_le16(out + offsetof(struct wifi_ap_config, beacon_interval),
               beacon_interval);

    store_le32(out + offsetof(struct wifi_ap_config, pairwise_cipher),
               nvs[offsetof(struct wifi_nvs, ap_p_cipher)]);
    out[offsetof(struct wifi_ap_config, csa_count)] =
        nvs[offsetof(struct wifi_nvs, ap_csa_count)];
    out[offsetof(struct wifi_ap_config, dtim_period)] =
        nvs[offsetof(struct wifi_nvs, ap_dtim_period)];
    out[offsetof(struct wifi_ap_config, ftm_responder)] =
        nvs[offsetof(struct wifi_nvs, ap_ftm_r)] != 0;
    out[offsetof(struct wifi_ap_config, pmf_cfg) +
        offsetof(struct wifi_pmf_config, capable)] =
        nvs[offsetof(struct wifi_nvs, ap_pmf_e)] != 0;
    out[offsetof(struct wifi_ap_config, pmf_cfg) +
        offsetof(struct wifi_pmf_config, required)] =
        nvs[offsetof(struct wifi_nvs, ap_pmf_r)] != 0;

    value = nvs[offsetof(struct wifi_nvs, ap_sae_h2e)];
    store_le32(out + offsetof(struct wifi_ap_config, sae_pwe_h2e),
               value == 0 ? 1u : value == 1 ? 2u : 3u);
    store_le16(out + offsetof(struct wifi_ap_config, bss_max_idle_cfg) +
                     offsetof(struct wifi_bss_max_idle_config, period),
               load_le16(nvs + offsetof(struct wifi_nvs, ap_bssmaxidle)));
    out[offsetof(struct wifi_ap_config, bss_max_idle_cfg) +
        offsetof(struct wifi_bss_max_idle_config, protected_keep_alive)] =
        nvs[offsetof(struct wifi_nvs, ap_pro_keep_a)] != 0;

    flags = (uint8_t)((nvs[offsetof(struct wifi_nvs, ap_wpa3_com)] & 1u) << 2);
    flags |= nvs[offsetof(struct wifi_nvs, ap_trans_d)] & 1u;
    out[WIFI_AP_CONFIG_FLAGS_OFFSET] =
        (uint8_t)((out[WIFI_AP_CONFIG_FLAGS_OFFSET] & 0xfau) | flags);

    wifi_api_unlock();
    return 0;
}
