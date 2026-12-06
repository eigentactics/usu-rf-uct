/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

/* Keep the external memset call. */
extern void *roc_memset(void *, int, size_t) __asm__("memset");

int esp_now_remain_on_channel(struct esp_now_remain_on_channel *roc)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (roc == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_roc_req request;

    roc_memset(&request.channel, 0,
               sizeof request - offsetof(struct wifi_roc_req, channel));
    /* WIFI_MODE_AP (2) selects the SoftAP interface. */
    request.ifx = (g_wifi_nvs->opmode == 2);
    request.type = roc->type;
    request.channel = roc->channel;
    request.sec_channel = roc->sec_channel;
    request.wait_time_ms = roc->wait_time_ms;

    struct wifi_ioctl_cmd *storage = g_osi_funcs_p->_wifi_zalloc(sizeof *storage);
    int result = ESP_ERR_NO_MEM;

    if (storage != NULL) {
        volatile struct wifi_ioctl_cmd *cmd = storage;
        cmd->cmd = WIFI_IOCTL_REMAIN_ON_CHAN;
        cmd->process = wifi_roc_process;
        cmd->reserved_08 = 1;
        cmd->req = &request;
        cmd->reserved_0a = 0;
        cmd->reserved_0c = 0;
        result = ieee80211_ioctl(storage);
    }

    roc->op_id = request.op_id;
    return result;
}
