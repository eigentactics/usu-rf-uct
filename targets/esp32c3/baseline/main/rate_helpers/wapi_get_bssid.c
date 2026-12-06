/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

void wapi_get_bssid(uint8_t *src, uint8_t *dst)
{
    if (src != NULL && dst != NULL)
        memcpy(dst, src + 210, 6);
}
