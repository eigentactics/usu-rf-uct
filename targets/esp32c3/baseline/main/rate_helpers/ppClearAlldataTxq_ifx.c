/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pp.h"

extern void *g_wifi_global_lock;

extern void ppClearTxq(uint8_t queue);
extern void esf_buf_recycle(struct esf_buf *buffer);

/* Drop every frame queued for one interface: its wait queue, then each
   data queue (3-15) bound to it. Returns the last unlock's result. */
uint32_t ppClearAlldataTxq_ifx(uint32_t ifx)
{
    uint32_t result;

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    for (;;) {
        struct pp_ebuf_queue *const q = &pTxRx->wait_txq[ifx];
        struct esf_buf *const buf = q->first;

        if (buf == NULL)
            break;

        struct esf_buf *const next = PP_EBUF_NEXT(buf);
        q->first = next;
        if (next == NULL)
            q->last = &q->first;
        PP_EBUF_NEXT(buf) = NULL;
        esf_buf_recycle(buf);
    }

    result = (uint32_t)g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    for (uint32_t queue = 3; queue < PP_TXQ_NUM; ++queue) {
        if (pTxRx->txq[queue].ifx == ifx) {
            g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
            ppClearTxq((uint8_t)queue);
            result = (uint32_t)g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
        }
    }

    return result;
}
