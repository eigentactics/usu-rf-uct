/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_core_event_duration_get(uint32_t event, uint32_t *duration)
{
    uint32_t slot;

    if (duration == NULL)
        return ESP_FAIL;

    switch (event) {
    case 4:  slot = 0; break;
    case 7:  slot = 1; break;
    case 9:  slot = 2; break;
    case 39: slot = 3; break;
    case 40: slot = 4; break;
    default:
        *duration = 0;
        return ESP_FAIL;
    }

    *duration = g_coex_param.event_duration[slot];
    return ESP_OK;
}
