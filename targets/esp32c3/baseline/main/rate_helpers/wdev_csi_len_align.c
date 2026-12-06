/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint32_t wdev_csi_len_align(void *arg)
{
    uint32_t word;
    memcpy(&word, (const unsigned char *)arg + 28, sizeof word);
    return (((word >> 8) & 0x3ffu) + 3u) & 0x7fcu;
}
