/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/dynamic_cs.h"

extern void set_rx_sense(int32_t);

typedef uint32_t cs_word_t __attribute__((__may_alias__));

static int32_t cs_signed_byte(uint8_t value)
{
    return value < 128 ? (int32_t)value : (int32_t)value - 256;
}

void update_cs_thres(int8_t sample)
{
    volatile uint8_t *const cs = g_dynamic_cs;
    volatile cs_word_t *const last_update =
        (volatile cs_word_t *)(g_dynamic_cs +
                               NET80211_DYNAMIC_CS_LAST_UPDATE);
    volatile const uint32_t *const timer =
        (volatile const uint32_t *)(uintptr_t)0x60035000u;

    int32_t previous = cs_signed_byte(cs[NET80211_DYNAMIC_CS_AVERAGE]);
    int32_t filtered = sample;
    if (previous != 0)
        filtered = (4 * previous + filtered) / 5;
    cs[NET80211_DYNAMIC_CS_AVERAGE] = (uint8_t)filtered;

    uint32_t first = *timer;
    uint32_t last = *last_update;
    if (first < last) {
        *last_update = *timer;
        return;
    }

    uint32_t now = *timer;
    if (now - last <= NET80211_DYNAMIC_CS_UPDATE_TICKS - 1u)
        return;

    *last_update = *timer;
    int32_t threshold = cs_signed_byte(
        (uint8_t)(filtered - cs[NET80211_DYNAMIC_CS_MARGIN]));
    int32_t lower = cs_signed_byte(cs[NET80211_DYNAMIC_CS_LOWER]);
    cs[NET80211_DYNAMIC_CS_CURRENT] = (uint8_t)threshold;

    if (threshold < lower) {
        cs[NET80211_DYNAMIC_CS_CURRENT] = (uint8_t)lower;
    } else {
        int32_t upper = cs_signed_byte(cs[NET80211_DYNAMIC_CS_UPPER]);
        if (threshold > upper)
            cs[NET80211_DYNAMIC_CS_CURRENT] = (uint8_t)upper;
    }

    set_rx_sense(cs_signed_byte(cs[NET80211_DYNAMIC_CS_CURRENT]));
}
