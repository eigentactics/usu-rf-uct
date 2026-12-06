/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t ieee80211_get_cipher_mic_len(uint8_t cipher)
{
    static const uint8_t mic_len[7] = {8, 8, 0, 0, 16, 16, 16};
    const uint8_t index = (uint8_t)(cipher - 3);

    return index < 7 ? mic_len[index] : 0;
}
