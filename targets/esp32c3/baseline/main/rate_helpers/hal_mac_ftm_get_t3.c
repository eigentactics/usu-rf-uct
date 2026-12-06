/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint64_t hal_mac_ftm_get_t3(const void *input)
{
    const unsigned char *bytes = input;
    uint32_t word36;
    uint32_t word40;

    memcpy(&word36, bytes + 36, sizeof word36);
    memcpy(&word40, bytes + 40, sizeof word40);

    return ((uint64_t)word36 * 80u + (word40 & 127u) - 640u) << 3;
}
