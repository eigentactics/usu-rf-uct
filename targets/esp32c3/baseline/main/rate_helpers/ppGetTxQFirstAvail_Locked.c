/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

struct esf_buf *ppGetTxQFirstAvail_Locked(uint32_t index)
{
    if (index >= PP_TXQ_NUM)
        return NULL;

    const struct pp_txq *const q = &pTxRx->txq[index];

    if (q->blocked != 0)
        return NULL;

    struct esf_buf *const head = q->frames.first;
    if (head == NULL)
        return NULL;

    return (head->txdesc->word0 & PP_TXDESC_PREFIXED) != 0 ? NULL : head;
}
