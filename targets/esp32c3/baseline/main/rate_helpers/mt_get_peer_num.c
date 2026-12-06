/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

int mt_get_peer_num(struct esp_now_peer_num *num)
{
    if (num != NULL) {
        num->total_num = g_mt.peer_num;
        num->encrypt_num = g_mt.encrypt_num;
        return ESP_OK;
    }

    ESPNOW_LOGE("Number is NULL");
    return ESP_ERR_ESPNOW_ARG;
}
