/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern uint8_t mesh_router_bssid[6];

int wifi_mesh_router_bssid_get_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    /* The request stores a native ILP32 pointer at byte offset 12. */
    const unsigned char *src = (const unsigned char *)arg + 12;
    void *dst;
    unsigned char *repr = (unsigned char *)&dst;

    for (size_t i = 0; i < sizeof dst; ++i)
        repr[i] = src[i];

    if (dst == NULL)
        return ESP_ERR_INVALID_ARG;

    /* Keep the external call even when the compiler can inline memcpy. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(dst, mesh_router_bssid, sizeof mesh_router_bssid);
    return 0;
}
