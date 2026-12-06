/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

int mt_register_send_cb(mt_send_cb_t cb)
{
    if (cb != NULL) {
        g_mt.send_cb = cb;
        return ESP_OK;
    }

    ESPNOW_LOGE("Send call back is NULL");
    return ESP_ERR_ESPNOW_INTERNAL;
}
