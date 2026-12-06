/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/lmac.h"
#include "pp/pp.h"

extern void ppResumeTxAMPDU(uint32_t);
extern uint32_t esf_buf_recycle(struct esf_buf *);

uint32_t ppDirectRecycleAmpdu(struct esf_buf *buf)
{
    uint32_t index = PP_TXDESC_QUEUE(PP_TXDESC_WORD4(buf->txdesc));
    uint32_t result;

    pTxRx->txq[index].ampdu = NULL;
    ppResumeTxAMPDU(index);

    do {
        struct pp_lldesc *const desc_last = buf->desc_last;
        struct esf_txdesc *const txdesc = buf->txdesc;
        struct esf_buf *const next = PP_EBUF_NEXT(buf);

        PP_EBUF_NEXT(buf) = NULL;
        desc_last->next = NULL;
        txdesc->word0 |= LMAC_TXDESC_AMPDU;
        result = esf_buf_recycle(buf);
        buf = next;
    } while (buf != NULL);

    return result;
}
