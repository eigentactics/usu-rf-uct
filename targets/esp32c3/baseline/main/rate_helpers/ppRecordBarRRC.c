/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

void ppRecordBarRRC(uint32_t index, uint32_t count)
{
    pTxRx->txq[index].bar_rrc = (uint8_t)count;
}
