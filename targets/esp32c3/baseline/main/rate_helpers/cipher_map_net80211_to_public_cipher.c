/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int cipher_map_net80211_to_public_cipher(uint32_t cipher)
{
    static const int8_t map[] = {0, 3, 12, 4, 12, 12, 12, 1, 2, 12, 7};

    return cipher <= 10u ? map[cipher] : 12;
}
