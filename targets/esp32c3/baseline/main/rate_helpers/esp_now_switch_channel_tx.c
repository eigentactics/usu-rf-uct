/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Use a separate C name so both copies remain calls to the external symbol. */
extern void *espnow_copy(void *, const void *, size_t) __asm__("memcpy");

int esp_now_switch_channel_tx(struct esp_now_switch_channel *config)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (config == NULL)
        return ESP_ERR_INVALID_ARG;

    uint16_t length = config->data_len;
    if (length == 0 || length > ESP_NOW_MAX_DATA_LEN_V2) {
        wifi_log(1, 2, 1, "data len error");
        return ESP_ERR_INVALID_ARG;
    }

    if (!espnow_lock_create())
        return ESP_ERR_ESPNOW_NO_MEM;

    espnow_lock();
    struct mt_peer *peer = mt_get_peer_info(config->dest_mac);
    if (peer == NULL) {
        espnow_unlock();
        wifi_log(1, 2, 1, "dest mac error, could not find the peer");
        return ESP_ERR_INVALID_ARG;
    }
    uint32_t ifx = peer->ifidx;
    espnow_unlock();

    length = config->data_len;
    struct wifi_action_tx_req *request =
        g_osi_funcs_p->_wifi_zalloc((size_t)length + sizeof *request);
    if (request == NULL) {
        wifi_log(1, 2, 1, "failed to allocate memory for offchan action tx req");
        return ESP_ERR_NO_MEM;
    }

    request->ifx = ifx;
    espnow_copy(request->dest_mac, config->dest_mac, ESP_NOW_ETH_ALEN);
    request->type = config->type;
    request->channel = config->channel;
    request->sec_channel = config->sec_channel;
    length = config->data_len;
    request->data_len = length;
    request->rx_cb = NULL;
    request->wait_time_ms = config->wait_time_ms;
    espnow_copy(request->data, config->data, length);

    int result = ESP_ERR_NO_MEM;
    struct wifi_ioctl_cmd *cmd = g_osi_funcs_p->_wifi_zalloc(sizeof *cmd);
    if (cmd != NULL) {
        cmd->cmd = WIFI_IOCTL_ACTION_TX;
        cmd->process = wifi_action_tx_process;
        cmd->reserved_08 = 1;
        cmd->reserved_0a = 0;
        cmd->reserved_0c = 0;
        cmd->req = request;
        result = ieee80211_ioctl(cmd);
    }

    /* The original reads op_id even if command allocation failed. */
    config->op_id = *(const volatile uint8_t *)&request->op_id;
    g_osi_funcs_p->_free(request);
    return result;
}
