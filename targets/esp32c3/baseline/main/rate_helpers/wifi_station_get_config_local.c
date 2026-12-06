/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"

/* Keep byte views so the typed-offset refactor remains codegen-identical. */
extern uint8_t wifi_station_get_config_ic[] __asm__("g_ic");
extern uint8_t *wifi_station_get_config_nvs __asm__("g_wifi_nvs");
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);
extern uint8_t *wifi_nvs_get(void);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

int wifi_station_get_config_local(void *config)
{
    uint8_t *out = config;

    if (out == NULL)
        return 258;

    wifi_api_lock();
    uint8_t *nvs = wifi_nvs_get();
    if (nvs == NULL) {
        wifi_api_unlock();
        return 0x3008;
    }

    if (load_le32(nvs + offsetof(struct wifi_nvs, sta_ssid)) == UINT32_MAX) {
        memset(nvs + offsetof(struct wifi_nvs, sta_ssid), 0,
               sizeof(((struct wifi_nvs *)0)->sta_ssid));
        memset(nvs + offsetof(struct wifi_nvs, sta_pswd), 0,
               sizeof(((struct wifi_sta_config *)0)->password));
    }

    memcpy(out + offsetof(struct wifi_sta_config, ssid),
           nvs + offsetof(struct wifi_nvs, sta_ssid) + sizeof(uint32_t),
           sizeof(((struct wifi_sta_config *)0)->ssid));
    memcpy(out + offsetof(struct wifi_sta_config, password),
           nvs + offsetof(struct wifi_nvs, sta_pswd),
           sizeof(((struct wifi_sta_config *)0)->password));
    store_le32(out + offsetof(struct wifi_sta_config, scan_method),
               nvs[offsetof(struct wifi_nvs, sta_scan_method)]);
    out[offsetof(struct wifi_sta_config, bssid_set)] =
        nvs[offsetof(struct wifi_nvs, bssid_set)];
    memcpy(out + offsetof(struct wifi_sta_config, bssid),
           nvs + offsetof(struct wifi_nvs, sta_bssid),
           sizeof(((struct wifi_sta_config *)0)->bssid));

    uint8_t channel = nvs[offsetof(struct wifi_nvs, sta_chan)];
    const uint8_t *global_nvs = wifi_station_get_config_nvs;
    out[offsetof(struct wifi_sta_config, channel)] = channel;

    uint16_t interval = (uint16_t)(
        nvs[offsetof(struct wifi_nvs, sta_lis_intval)] |
        ((uint16_t)nvs[offsetof(struct wifi_nvs, sta_lis_intval) + 1] << 8));
    out[offsetof(struct wifi_sta_config, listen_interval)] = (uint8_t)interval;
    out[offsetof(struct wifi_sta_config, listen_interval) + 1] =
        (uint8_t)(interval >> 8);

    store_le32(out + offsetof(struct wifi_sta_config, sort_method),
               nvs[offsetof(struct wifi_nvs, sta_sort_method)]);
    store_le32(out + offsetof(struct wifi_sta_config, threshold) +
                     offsetof(struct wifi_scan_threshold, authmode),
               nvs[offsetof(struct wifi_nvs, sta_minauth)]);
    out[offsetof(struct wifi_sta_config, threshold) +
        offsetof(struct wifi_scan_threshold, rssi)] =
        nvs[offsetof(struct wifi_nvs, sta_minrssi)];
    out[offsetof(struct wifi_sta_config, pmf_cfg) +
        offsetof(struct wifi_pmf_config, capable)] =
        nvs[offsetof(struct wifi_nvs, sta_pmf_e)] != 0;
    out[offsetof(struct wifi_sta_config, pmf_cfg) +
        offsetof(struct wifi_pmf_config, required)] =
        nvs[offsetof(struct wifi_nvs, sta_pmf_r)] != 0;

    unsigned global_flags =
        ((global_nvs[offsetof(struct wifi_nvs, sta_maxbw5g)] & 1u) << 6) |
        ((global_nvs[offsetof(struct wifi_nvs, sta_maxbw2g)] & 1u) << 5);
    uint8_t flag1 = nvs[offsetof(struct wifi_nvs, sta_btm_e)];
    uint8_t old_flags = out[WIFI_STA_CONFIG_FLAGS2_OFFSET + 2];
    uint8_t flag0 = nvs[offsetof(struct wifi_nvs, sta_rrm_e)];
    uint8_t flag2 = nvs[offsetof(struct wifi_nvs, sta_mbo_e)];
    out[WIFI_STA_CONFIG_FLAGS2_OFFSET + 2] =
        (uint8_t)((old_flags & 0x9fu) | global_flags);

    unsigned flags = (flag0 & 1u) |
                     ((flag1 & 1u) << 1) |
                     ((flag2 & 1u) << 2) |
                     ((nvs[offsetof(struct wifi_nvs, sta_ft)] & 1u) << 3) |
                     ((nvs[offsetof(struct wifi_nvs, sta_owe)] & 1u) << 4);
    out[offsetof(struct wifi_sta_config, failure_retry_cnt)] =
        nvs[offsetof(struct wifi_nvs, sta_bss_retry)];
    flags |= ((nvs[offsetof(struct wifi_nvs, sta_trans_d)] & 1u) << 5) |
             ((nvs[offsetof(struct wifi_nvs, sta_wpa3_com_d)] & 1u) << 6);
    out[WIFI_STA_CONFIG_FLAGS_OFFSET + 2] =
        (uint8_t)((out[WIFI_STA_CONFIG_FLAGS_OFFSET + 2] & 0x80u) | flags);

    uint8_t mode = nvs[offsetof(struct wifi_nvs, sta_sae_h2e)];
    store_le32(out + offsetof(struct wifi_sta_config, sae_pwe_h2e),
               mode == 0 ? 1u : mode == 1 ? 2u : 3u);
    store_le32(out + offsetof(struct wifi_sta_config, sae_pk_mode),
               nvs[offsetof(struct wifi_nvs, sta_sae_pk_mode)]);
    memcpy(out + offsetof(struct wifi_sta_config, sae_h2e_identifier),
           nvs + offsetof(struct wifi_nvs, sta_sae_h2e_id),
           sizeof(((struct wifi_sta_config *)0)->sae_h2e_identifier));

    if (load_le32(wifi_station_get_config_ic +
                  offsetof(struct ieee80211com, mesh_enabled)) != 0)
        out[offsetof(struct wifi_sta_config, channel)] =
            nvs[offsetof(struct wifi_nvs, sta_chan)];

    wifi_api_unlock();
    return 0;
}
