/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern uint32_t map_assoc_expire;

int wifi_mesh_assoc_expire_set_progress(void *arg)
{
    uint32_t expire;

    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    memcpy(&expire, (const unsigned char *)arg + 12, sizeof expire);
    if (expire == 0)
        return ESP_ERR_INVALID_ARG;

    map_assoc_expire = expire;
    return 0;
}
