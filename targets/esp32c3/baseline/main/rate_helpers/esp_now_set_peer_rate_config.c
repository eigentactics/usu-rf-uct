/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

/* wifi_phy_mode_t WIFI_PHY_MODE_LR and the two LoRa rates it accepts. */
#define WIFI_PHY_MODE_LR            0
#define WIFI_PHY_MODE_MAX           6
#define WIFI_PHY_RATE_LORA_250K     41
#define WIFI_PHY_RATE_LORA_500K     42
#define WIFI_PHY_RATE_MAX           42

int esp_now_set_peer_rate_config(const uint8_t *peer_addr,
                                 const struct esp_now_rate_config *config)
{
    int result;

    if (!espnow_lock_create())
        return ESP_ERR_ESPNOW_NO_MEM;

    espnow_lock();

    if (!ieee80211_espnow_get_init_flag()) {
        ESPNOW_LOGE("esp now not init!");
        result = ESP_ERR_ESPNOW_NOT_INIT;
        goto unlock;
    }

    if (config == NULL || peer_addr == NULL ||
        config->rate > WIFI_PHY_RATE_MAX || config->phymode > WIFI_PHY_MODE_MAX) {
        ESPNOW_LOGE("invalid parameter");
        result = ESP_ERR_ESPNOW_ARG;
        goto unlock;
    }

    if (config->phymode == WIFI_PHY_MODE_LR) {
        if (!g_wifi_nvs->sta_lowrate && !g_wifi_nvs->ap_lowrate) {
            ESPNOW_LOGE("invalid format, need change phy mode to LR");
            result = ESP_ERR_ESPNOW_ARG;
            goto unlock;
        }
        if (config->rate != WIFI_PHY_RATE_LORA_250K &&
            config->rate != WIFI_PHY_RATE_LORA_500K) {
            ESPNOW_LOGE("invalid LR rate, need change rate to "
                        "WIFI_PHY_RATE_LORA_250K or WIFI_PHY_RATE_LORA_500K");
            result = ESP_ERR_ESPNOW_ARG;
            goto unlock;
        }
    }

    struct esp_now_peer_info *peer = g_osi_funcs_p->_wifi_malloc(sizeof *peer);
    if (peer == NULL) {
        ESPNOW_LOGE("Malloc peer fail");
        result = ESP_ERR_ESPNOW_NO_MEM;
        goto unlock;
    }

    result = ESP_ERR_ESPNOW_ARG;
    if (mt_get_peer(peer_addr, peer) == ESP_OK) {
        if (config->phymode == WIFI_PHY_MODE_LR &&
            ((peer->ifidx == WIFI_IF_STA && !g_wifi_nvs->sta_lowrate) ||
             (peer->ifidx == WIFI_IF_AP && !g_wifi_nvs->ap_lowrate))) {
            ESPNOW_LOGE("invalid format, need change phy mode to LR");
        } else {
            result = mt_set_peer_rate_config(peer, config);
        }
    }
    g_osi_funcs_p->_free(peer);

unlock:
    espnow_unlock();
    return result;
}
