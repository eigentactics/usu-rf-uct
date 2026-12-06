/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

int mt_get_version(uint32_t *version)
{
    if (version != NULL) {
        *version = g_mt_version;
        return ESP_OK;
    }

    ESPNOW_LOGE("Version is NULL");
    return ESP_ERR_ESPNOW_ARG;
}
