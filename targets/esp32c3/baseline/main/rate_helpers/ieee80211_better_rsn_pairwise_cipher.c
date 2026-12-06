/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern uint32_t ieee80211_rsn_cipher_priority(uint32_t);

int ieee80211_better_rsn_pairwise_cipher(uint32_t cipher)
{
    uint32_t current = ieee80211_rsn_cipher_priority(g_ic.sta_security.pairwise_cipher);
    uint32_t candidate = ieee80211_rsn_cipher_priority(cipher);

    /* Flipping the sign bit makes unsigned ordering match RV32 signed slt. */
    return (candidate ^ UINT32_C(0x80000000)) <
           (current ^ UINT32_C(0x80000000));
}
