/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

extern uint64_t s_tbttstart;

typedef uint32_t tbtt_word_t __attribute__((__may_alias__));

void hal_set_sta_tbtt(uint32_t start_lo, uint32_t start_hi,
                      uint32_t interval, uint32_t upper, uint32_t lower)
{
    uint32_t value;

    value = WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0));
    WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0)) =
        (value & ~WIFI_TSF_TBTT_INTERVAL_MASK) |
        ((interval >> WIFI_TSF_TU_SHIFT) & WIFI_TSF_TBTT_INTERVAL_MASK);

    /* Retail stores the two halves as separate words, low first. */
    volatile tbtt_word_t *start = (volatile tbtt_word_t *)&s_tbttstart;
    start[0] = start_lo;
    start[1] = start_hi;

    value = WIFI_MAC_REG32(WIFI_TSF_TBTT_START_REG);
    WIFI_MAC_REG32(WIFI_TSF_TBTT_START_REG) =
        (value & ~WIFI_TSF_TBTT_START_MASK) | (start_lo & WIFI_TSF_TBTT_START_MASK);
    WIFI_MAC_REG32(WIFI_TSF_CTRL_REG) |= WIFI_TSF_CTRL_TBTT_START_LOAD(0);

    value = WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0));
    WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0)) =
        (value & WIFI_TSF_TBTT_INTERVAL_MASK) | (upper << WIFI_TSF_TBTT_EARLY_TIME_SHIFT);

    value = WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG);
    WIFI_MAC_REG32(WIFI_TSF_WAKEUP_REG) =
        (value & ~WIFI_TSF_WAKEUP_EARLY_TIME_MASK) | (lower & WIFI_TSF_WAKEUP_EARLY_TIME_MASK);
}
