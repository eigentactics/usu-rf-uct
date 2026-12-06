/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern unsigned char mesh_router_bssid[6];

int wifi_mesh_router_bssid_set_progress(void *arg)
{
    const void *src;

    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    const unsigned char *field = (const unsigned char *)arg + 12;
    unsigned char *repr = (unsigned char *)&src;
    for (size_t i = 0; i < sizeof src; ++i)
        repr[i] = field[i];

    if (src == NULL)
        return ESP_ERR_INVALID_ARG;

    /* Keep the external call even when memcpy is treated as a builtin. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(mesh_router_bssid, src, 6);
    return 0;
}
