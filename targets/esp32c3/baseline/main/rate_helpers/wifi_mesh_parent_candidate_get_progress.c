/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern void mesh_get_parent_candidate(void *);

int wifi_mesh_parent_candidate_get_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    void *candidate;
    memcpy(&candidate, (const unsigned char *)arg + 12, sizeof candidate);
    mesh_get_parent_candidate(candidate);
    return 0;
}
