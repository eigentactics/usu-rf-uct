/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* Returns 1 when the index is not registered. */
uint32_t ppUnregisterTxCallback(uint32_t index)
{
    struct pp_txrx *const ctx = pTxRx;
    uint32_t bit = UINT32_C(1) << (index & 31u);
    uint32_t mask = ctx->tx_cb_mask;
    uint32_t mask_alt = ctx->tx_cb_mask_alt;

    if (((mask | mask_alt) & bit) == 0u)
        return 1u;

    ctx->tx_cb_mask = mask & ~bit;
    ctx->tx_cb_mask_alt = mask_alt & ~bit;
    ctx->tx_cb[index] = 0u;
    return 0u;
}
