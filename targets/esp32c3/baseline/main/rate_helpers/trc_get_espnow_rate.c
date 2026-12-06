/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint32_t g_espnow_rate[2];

uint32_t trc_get_espnow_rate(uint8_t index)
{
    return g_espnow_rate[index];
}
