/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"
#include "core/wifi_menuconfig.h"

extern void wifi_log(int, int, int, const char *, ...);

/* wpa_crypto_funcs_t size and version this firmware expects. */
#define WPA_CRYPTO_FUNCS_SIZE 52u
#define WPA_CRYPTO_FUNCS_VERSION 1u

int wifi_menuconfig_init(const struct wifi_init_config *config)
{
    struct wifi_menuconfig *menu = &g_wifi_menuconfig;

    memset(menu, 0, sizeof *menu);

    if (config == NULL) {
        wifi_log(1, 1, 1, "parameter config should not be NULL");
        return ESP_ERR_INVALID_ARG;
    }

    if ((uint32_t)config->magic != WIFI_INIT_CONFIG_MAGIC) {
        wifi_log(1, 1, 1, "invalid magic number %x, call WIFI_INIT_CONFIG_DEFAULT to init config",
                 (unsigned)config->magic);
        return ESP_ERR_INVALID_ARG;
    }

    uint32_t crypto_size = config->wpa_crypto_funcs.size;
    uint32_t crypto_version = config->wpa_crypto_funcs.version;
    if (crypto_size != WPA_CRYPTO_FUNCS_SIZE || crypto_version != WPA_CRYPTO_FUNCS_VERSION) {
        wifi_log(1, 1, 1, "wpa crypto funcs expected size=%d version=%d, actual size=%d version=%d",
                 WPA_CRYPTO_FUNCS_SIZE, WPA_CRYPTO_FUNCS_VERSION, (unsigned)crypto_size, (unsigned)crypto_version);
        return ESP_ERR_INVALID_ARG;
    }

    /* The range checks compare unsigned, so negative counts are out of range too. */
    uint32_t static_rx = (uint32_t)config->static_rx_buf_num;
    if (static_rx - 2u > 30u) {
        wifi_log(1, 1, 1, "static rx buf number %d is out of range", (unsigned)static_rx);
        return ESP_ERR_INVALID_ARG;
    }

    int dynamic_rx = config->dynamic_rx_buf_num;
    if (dynamic_rx > 1024) {
        wifi_log(1, 1, 1, "dynamic rx buf number %d is out of range", dynamic_rx);
        return ESP_ERR_INVALID_ARG;
    }

    int tx_buf_type = config->tx_buf_type;
    if (tx_buf_type == 0) {
        uint32_t count = (uint32_t)config->static_tx_buf_num;
        if (count - 1u > 63u) {
            wifi_log(1, 1, 1, "static tx buf number %d is out of range", (unsigned)count);
            return ESP_ERR_INVALID_ARG;
        }
    } else if (tx_buf_type == 1) {
        uint32_t count = (uint32_t)config->dynamic_tx_buf_num;
        if (count - 1u > 127u) {
            wifi_log(1, 1, 1, "dynamic tx buf number %d is out of range", (unsigned)count);
            return ESP_ERR_INVALID_ARG;
        }
    } else {
        wifi_log(1, 1, 1, "tx buf type %d error", (unsigned)tx_buf_type);
        return ESP_ERR_INVALID_ARG;
    }

    uint32_t mgmt_sbuf_num = (uint32_t)config->mgmt_sbuf_num;
    if (mgmt_sbuf_num - 6u > 26u) {
        wifi_log(1, 1, 1, "management short buf number %d is out of range", (unsigned)mgmt_sbuf_num);
        return ESP_ERR_INVALID_ARG;
    }

    if (config->ampdu_rx_enable != 0) {
        uint32_t rx_ba_win = (uint32_t)config->rx_ba_win;
        if (rx_ba_win - 2u > 30u) {
            wifi_log(1, 1, 1, "rx ba window %d error", (unsigned)rx_ba_win);
            return ESP_ERR_INVALID_ARG;
        }
    }

    if ((uint32_t)config->wifi_task_core_id > 1u) {
        wifi_log(1, 1, 1, "invalid core id %d", (unsigned)config->wifi_task_core_id);
        return ESP_ERR_INVALID_ARG;
    }

    menu->static_rx_buf_num = config->static_rx_buf_num;
    menu->dynamic_rx_buf_num = config->dynamic_rx_buf_num;
    menu->tx_buf_type = config->tx_buf_type;
    menu->static_tx_buf_num = config->static_tx_buf_num;
    menu->dynamic_tx_buf_num = config->dynamic_tx_buf_num;
    menu->cache_tx_buf_num = config->cache_tx_buf_num;
    menu->csi_enable = config->csi_enable;
    menu->ampdu_rx_enable = config->ampdu_rx_enable;
    menu->ampdu_tx_enable = config->ampdu_tx_enable;
    menu->nvs_enable = config->nvs_enable != 0;
    menu->nano_enable = config->nano_enable != 0;
    menu->rx_ba_win = config->rx_ba_win;
    menu->wifi_task_core_id = config->wifi_task_core_id;
    menu->beacon_max_len = config->beacon_max_len;
    menu->mgmt_sbuf_num = config->mgmt_sbuf_num;
    menu->feature_caps = config->feature_caps;
    menu->sta_disconnected_pm = config->sta_disconnected_pm;
    menu->amsdu_tx_enable = config->amsdu_tx_enable;
    menu->espnow_max_encrypt_num = config->espnow_max_encrypt_num;
    menu->rx_mgmt_buf_type = config->rx_mgmt_buf_type;
    menu->rx_mgmt_buf_num = config->rx_mgmt_buf_num;
    menu->tx_hetb_queue_num = config->tx_hetb_queue_num;
    menu->dump_hesigb_enable = config->dump_hesigb_enable;
    if (config->dump_hesigb_enable != 0)
        wifi_log(1, 1, 2, "Enable dump HE-SIGB");
    menu->wifi_task_stack_size = config->wifi_task_stack_size;
    return 0;
}
