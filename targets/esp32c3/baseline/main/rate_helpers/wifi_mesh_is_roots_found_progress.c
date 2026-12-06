/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern void *esp_mesh_quick_funcs[];

int wifi_mesh_is_roots_found_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    int (*callback)(void *) = (int (*)(void *))esp_mesh_quick_funcs[12];
    uint8_t in_progress = 0;

    if (callback != NULL)
        in_progress = (uint8_t)(callback(NULL) != 0);

    uint8_t *out;
    memcpy(&out, (const uint8_t *)arg + 12, sizeof out);
    *out = in_progress;
    return 0;
}
