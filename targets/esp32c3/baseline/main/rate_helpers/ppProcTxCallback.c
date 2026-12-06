/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern int __ctzsi2(uint32_t);

typedef uint32_t (*pp_tx_cb_t)(struct esf_buf *);

/* Returns the last callback's result, or the last index when its slot is
   not registered under this selector's mask (the retail a0). */
uint32_t ppProcTxCallback(struct esf_buf *buf, uint32_t selector)
{
    uint32_t pending = buf->txdesc->cb_mask;
    uint32_t result = (uint32_t)(uintptr_t)buf;

    while (pending != 0u) {
        uint32_t index = (uint32_t)__ctzsi2(pending);
        const struct pp_txrx *const ctx = pTxRx;
        uint32_t bit = UINT32_C(1) << index;
        uint32_t enabled = selector != 0u ? ctx->tx_cb_mask_alt : ctx->tx_cb_mask;

        result = index;
        if ((enabled & bit) != 0u) {
            uint32_t entry = ctx->tx_cb[index];
            if (entry != 0u)
                result = ((pp_tx_cb_t)(uintptr_t)entry)(buf);
        }

        pending &= ~bit;
    }

    return result;
}
