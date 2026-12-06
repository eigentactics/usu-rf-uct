/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/lmac.h"
#include "pp/pp.h"

extern uint32_t GetAccess(uint32_t);
extern void ppResumeTxAMPDU(uint32_t);
extern uint32_t lmacDiscardAgedMSDU(uint32_t, struct esf_buf *, uint32_t);

uint32_t ppRecycleAmpdu(struct esf_buf *buf, uint32_t final_arg)
{
    struct esf_txdesc *txdesc = buf->txdesc;
    uint32_t ac = (txdesc->word1 >> 4) & 15u;
    uint32_t index = PP_TXDESC_QUEUE(PP_TXDESC_WORD4(txdesc));
    uint32_t access = GetAccess(ac);

    pTxRx->txq[index].ampdu = NULL;
    ppResumeTxAMPDU(index);

    for (;;) {
        struct pp_lldesc *const desc_last = buf->desc_last;
        txdesc = buf->txdesc;
        struct esf_buf *const next = PP_EBUF_NEXT(buf);

        PP_EBUF_NEXT(buf) = NULL;
        desc_last->next = NULL;
        txdesc->word0 |= LMAC_TXDESC_AMPDU;

        if (next == NULL)
            return lmacDiscardAgedMSDU(access, buf, final_arg);

        (void)lmacDiscardAgedMSDU(access, buf, 0u);
        buf = next;
    }
}
