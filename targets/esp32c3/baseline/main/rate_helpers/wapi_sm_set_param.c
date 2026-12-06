/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

int wapi_sm_set_param(uint8_t *sm, uint32_t param, uint32_t value)
{
    if (sm == NULL)
        return -1;

    switch (param) {
    case 0:
        memcpy(sm + 8, &value, sizeof value);
        break;
    case 1:
        memcpy(sm + 372, &value, sizeof value);
        break;
    case 2:
        memcpy(sm + 376, &value, sizeof value);
        break;
    case 3:
        memcpy(sm + 380, &value, sizeof value);
        break;
    default:
        break;
    }

    return 0;
}
