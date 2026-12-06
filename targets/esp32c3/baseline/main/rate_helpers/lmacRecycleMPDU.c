/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern void lmacTxDone(void *, uint32_t);

void lmacRecycleMPDU(void *ac_arg, void *mpdu, uint8_t status)
{
    struct lmac_ac *ac = ac_arg;
    struct esf_buf *frame = mpdu;

    ac->recycle_count++;
    frame->txdesc->tx_status = 1;

    lmacTxDone(mpdu, (uint32_t)status);
}
