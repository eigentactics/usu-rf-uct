/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern uint32_t rcSetBarRate(struct esf_txdesc *txdesc, uint32_t rate);

/* Returns the last rcSetBarRate() result. Retail loads both pointers a byte
   at a time; they are aligned, so plain loads read the same values. */
uint32_t ppSetBarRate(uint32_t rate)
{
    uint32_t result = 0;

    for (unsigned ac = 0; ac < 4; ++ac)
        result = rcSetBarRate(pTxRx->bar_frame[ac]->txdesc, rate);

    return result;
}
