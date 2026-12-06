/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint32_t wapi_sm_get_param(uint8_t *sm, uint32_t param)
{
    uint32_t value;

    if (sm == 0)
        return 0;

    switch (param) {
    case 0:
        memcpy(&value, sm + 8, sizeof value);
        break;
    case 1:
        memcpy(&value, sm + 372, sizeof value);
        break;
    case 2:
        memcpy(&value, sm + 376, sizeof value);
        break;
    case 3:
        memcpy(&value, sm + 380, sizeof value);
        break;
    default:
        return 0;
    }

    return value;
}
