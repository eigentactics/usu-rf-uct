/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

int scan_fill_wps_scan_ie(const uint8_t *src, uint8_t *dst)
{
    uint32_t word;
    uint16_t halfword;

    memcpy(&word, src, sizeof word);
    memcpy(dst, &word, sizeof word);

    dst[4] = src[4];

    memcpy(&halfword, src + 6, sizeof halfword);
    memcpy(dst + 6, &halfword, sizeof halfword);

    memcpy(&word, src + 36, sizeof word);
    memcpy(dst + 8, &word, sizeof word);

    memcpy(&word, src + 52, sizeof word);
    memcpy(dst + 12, &word, sizeof word);

    memcpy(&word, src + 60, sizeof word);
    memcpy(dst + 16, &word, sizeof word);

    memcpy(&word, src + 80, sizeof word);
    memcpy(dst + 20, &word, sizeof word);

    return 0;
}
