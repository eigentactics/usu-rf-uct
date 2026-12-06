/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern void mesh_get_parent_monitor_config(void *);

int wifi_mesh_parent_monitor_get_progress(void *arg)
{
    void *config;

    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    memcpy(&config, (const unsigned char *)arg + 12, sizeof config);
    mesh_get_parent_monitor_config(config);
    return 0;
}
