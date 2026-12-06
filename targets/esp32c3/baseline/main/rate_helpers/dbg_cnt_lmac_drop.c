/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/esf_buf.h"
#include "pp/lmac.h"

/* This call site passes the frame in a0 and tests all of a0 on return. */
extern uint32_t lmac_msdu_aged_rv32(void *) __asm__("lmacMSDUAged");

void dbg_cnt_lmac_drop(void *arg)
{
    if (arg == 0)
        return;

    const struct esf_buf *eb = arg;
    const struct esf_txdesc *desc = eb->txdesc;
    uint32_t index = (desc->word1 >> 4) & 15u;

    if (index >= LMAC_TX_CNT_NUM)
        return;

    struct lmac_tx_cnt *cnt = &g_lmac_cnt.tx[index];
    if (desc->short_retry >= lmacConfMib.short_retry_limit)
        cnt->src++;
    else if (desc->long_retry >= lmacConfMib.long_retry_limit)
        cnt->lrc++;
    else if (lmac_msdu_aged_rv32(arg) != 0u)
        cnt->age++;
    else
        cnt->to++;
}
