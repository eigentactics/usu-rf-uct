/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* Returns 1 when the index is already registered in either mask. */
uint32_t ppRegisterTxCallback(uint32_t callback, uint32_t index,
                              uint32_t selector)
{
    struct pp_txrx *const ctx = pTxRx;
    uint32_t bit = UINT32_C(1) << (index & 31u);
    uint32_t mask = ctx->tx_cb_mask;

    if ((mask & bit) != 0)
        return 1;

    uint32_t mask_alt = ctx->tx_cb_mask_alt;

    if ((mask_alt & bit) != 0)
        return 1;

    if (selector != 0)
        ctx->tx_cb_mask_alt = mask_alt | bit;
    else
        ctx->tx_cb_mask = mask | bit;

    ctx->tx_cb[index] = callback;
    return 0;
}
