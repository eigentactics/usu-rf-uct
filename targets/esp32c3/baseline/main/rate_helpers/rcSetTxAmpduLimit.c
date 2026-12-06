/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

void rcSetTxAmpduLimit(struct trc *trc, uint16_t limit)
{
    uint16_t cap = trc->ampdu_max_len;

    trc->ampdu_limit = limit < cap ? limit : cap;

    uint16_t half = (uint16_t)(limit >> 1);
    if (half > cap)
        half = cap;
    trc->ampdu_limit_half = half;
}
