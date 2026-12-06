/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern void mesh_set_parent_candidate(void *, uint32_t, uint32_t);

int wifi_mesh_parent_candidate_set_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    const unsigned char *request = arg;
    void *candidate;
    memcpy(&candidate, request + 12, sizeof candidate);
    if (candidate == NULL)
        return ESP_ERR_INVALID_ARG;

    const unsigned char *params;
    memcpy(&params, request + 20, sizeof params);
    if (params == NULL)
        return ESP_ERR_INVALID_ARG;

    uint32_t first, second;
    memcpy(&second, params + 4, sizeof second);
    memcpy(&first, params, sizeof first);
    mesh_set_parent_candidate(candidate, first, second);
    return 0;
}
