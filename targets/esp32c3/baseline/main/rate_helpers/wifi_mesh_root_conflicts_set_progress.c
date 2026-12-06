/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/wifi_defs.h"

extern uint8_t g_mesh_root_conflicts_allowed;

int wifi_mesh_root_conflicts_set_progress(void *arg)
{
    if (!arg)
        return ESP_ERR_INVALID_ARG;

    g_mesh_root_conflicts_allowed = ((const unsigned char *)arg)[8] != 0;
    return 0;
}
