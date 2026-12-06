/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>

#include "pp/pp.h"

extern uint8_t pp_sig_cnt[33];

extern void dbg_lmac_init(void);
extern void ppInitTxq(void);
extern uint32_t esf_buf_setup(uint32_t);
extern void pp_deattach(void);
extern struct esf_buf *ppPrepareBarFrame(uint8_t);

/* Each RX DMA block is 1600 bytes (ppRecycleRxPkt() checks returned ones). */
#define PP_RX_BLOCK_SIZE 1600u

uint32_t pp_attach(uint32_t arg)
{
    /* Keep the three external calls even when memset is a compiler builtin. */
    void *(*volatile clear)(void *, int, size_t) = memset;

    clear(pp_sig_cnt, 0, sizeof pp_sig_cnt);
    clear(bars, 0, sizeof bars);
    clear(&TxRxCxt, 0, sizeof TxRxCxt);

    pTxRx->rx_block_size = PP_RX_BLOCK_SIZE;
    dbg_lmac_init();
    ppInitTxq();

    struct pp_txrx *ctx = pTxRx;
    pp_ebuf_queue_init(&ctx->wait_txq[0]);
    pp_ebuf_queue_init(&ctx->wait_txq[1]);
    pp_ebuf_queue_init(&ctx->txdone_q);
    pp_ebuf_queue_init(&ctx->rxq);

    uint32_t result = esf_buf_setup(arg);
    if (result != 0) {
        pp_deattach();
        return result;
    }

    for (unsigned i = 0; i < 4; ++i) {
        ctx = pTxRx;
        ctx->bar_frame[i] = ppPrepareBarFrame((uint8_t)i);
    }

    ctx = pTxRx;
    ctx->reserved_1d = 1;
    ctx->bar_frame[4] = NULL;
    ctx->reserved_358 = 256;
    ctx->reserved_1e = 0;

    return result;
}
