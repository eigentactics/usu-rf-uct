/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

int wifi_softap_cacl_mac(uint8_t *dst, const uint8_t *src)
{
    if (!dst || !src)
        return 0;

    memcpy(dst, src, 5);
    dst[5] = (uint8_t)(src[5] + 1);
    return 1;
}
