/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

#include <string.h>

int mt_set_pmk(const uint8_t *pmk)
{
    if (pmk != NULL) {
        memcpy(g_mt.pmk, pmk, sizeof g_mt.pmk);
        return ESP_OK;
    }

    ESPNOW_LOGE("PMK is NULL");
    return ESP_ERR_ESPNOW_ARG;
}
