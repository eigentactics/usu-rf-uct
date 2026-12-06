/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t ieee80211_gettid(const uint8_t *frame)
{
    const uint8_t fc0 = frame[0];

    if ((fc0 & 0x0c) == 0)
        return 17;

    if ((fc0 & 0x8c) != 0x88)
        return 16;

    return frame[(frame[1] & 0x03) == 0x03 ? 30 : 24] & 0x0f;
}
