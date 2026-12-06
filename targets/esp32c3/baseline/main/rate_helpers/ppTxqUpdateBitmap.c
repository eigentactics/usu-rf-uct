/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

void ppTxqUpdateBitmap(uint32_t queue, uint32_t start, uint32_t bitmap_hi,
                       uint32_t bitmap_lo, uint32_t increment)
{
    struct pp_txq *const q = &pTxRx->txq[queue];

    q->ba_bitmap[0] = bitmap_lo;
    uint8_t previous = q->bar_rrc;
    q->ba_start = (uint16_t)start;
    q->ba_bitmap[1] = bitmap_hi;
    q->bar_rrc = (uint8_t)(increment + previous);
}
