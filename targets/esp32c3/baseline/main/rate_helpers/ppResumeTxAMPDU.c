/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

void ppResumeTxAMPDU(uint32_t index)
{
    struct pp_txq *const q = &pTxRx->txq[index];

    q->bar_rrc = 0;
    q->ampdu_paused = 0;
}
