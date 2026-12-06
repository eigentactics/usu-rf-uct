/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

void ppPauseTxAMPDU(uint32_t index)
{
    pTxRx->txq[index].ampdu_paused = 1;
}
