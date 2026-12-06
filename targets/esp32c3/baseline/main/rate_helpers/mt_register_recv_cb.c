/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

int mt_register_recv_cb(mt_recv_cb_t cb)
{
    if (cb != NULL) {
        g_mt.recv_cb = cb;
        return ESP_OK;
    }

    ESPNOW_LOGE("Recv call back is NULL");
    return ESP_ERR_ESPNOW_INTERNAL;
}
