/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pp.h"

extern uint8_t g_mesh_is_started;
extern void ppProcessWaitingQueue(uint32_t);
extern uint32_t pm_on_data_tx(uint32_t, uint32_t);
extern uint32_t ppSearchTxQueue(uint32_t, uint32_t, uint32_t, uint32_t);

static inline void set_queue(struct esf_txdesc *ctrl, uint32_t word,
                             uint32_t queue)
{
    PP_TXDESC_WORD4(ctrl) =
        (word & 0xff0fffffu) | ((queue & 15u) << 20);
}

uint32_t ppMapTxQueue(struct esf_buf *tx)
{
    uint8_t *frame = tx->desc->buf;
    struct esf_txdesc *ctrl = tx->txdesc;
    uint32_t flags = ctrl->word0;
    uint8_t *peer = PP_EBUF_NODE(tx);

    if (flags & PP_TXDESC_PREFIXED)
        frame += 8u;

    /* Retail passes the current buffer although the callee ignores it. */
    ppProcessWaitingQueue((uint32_t)(uintptr_t)tx);

    ctrl = tx->txdesc;
    uint32_t selector = ctrl->word1;
    if ((selector & 0xf0u) == 0x40u) {
        set_queue(ctrl, PP_TXDESC_WORD4(ctrl), 2u);
        return 0;
    }

    uint32_t word = PP_TXDESC_WORD4(ctrl);
    uint32_t fc = frame[0];
    uint32_t ifidx = (word >> 19) & 1u;

    /* peer remains an evidence-limited PP rate-control object, not the
       much larger net80211 node.  Byte 11 bit 7 selects the direct queue. */
    if (peer == 0 || (peer[11] & 0x80u)) {
        ((uint8_t *)&ctrl->word1)[0] = 7u;
        set_queue(ctrl, PP_TXDESC_WORD4(ctrl), ifidx);
        (void)pm_on_data_tx(ifidx, 0u);
        return 0;
    }

    uint32_t type = fc & PP_FC0_TYPE_MASK;
    if (type == PP_FC0_TYPE_MGMT) {
        ((uint8_t *)&ctrl->word1)[0] = 7u;
        set_queue(ctrl, word, ifidx);
        if (pm_on_data_tx(ifidx, 1u) == 0)
            return 0;
        if (g_mesh_is_started != 0)
            return 1;
        if ((fc & PP_FC0_SUBTYPE_MASK) == PP_FC0_SUBTYPE_PROBE_REQ) {
            frame[1] |= PP_FC1_POWER_MGMT;
            return 0;
        }
        return (tx->txdesc->word0 & 0x10000u) == 0;
    }

    uint32_t use_pm = ctrl->word0 & 0x2000u;
    if (!use_pm && type == PP_FC0_TYPE_DATA &&
        (fc & PP_FC0_DATA_NULL_MASK) == PP_FC0_DATA_NULL) {
        ((uint8_t *)&ctrl->word1)[0] = 7u;
        set_queue(ctrl, word, ifidx);
        return 0;
    }

    peer = PP_EBUF_NODE(tx);
    uint32_t queue = ppSearchTxQueue(ifidx, peer[128],
                                    selector & 15u, (selector >> 4) & 15u);
    if (queue == PP_TXQ_NONE)
        return 1;

    set_queue(ctrl, PP_TXDESC_WORD4(ctrl), queue);
    return use_pm ? pm_on_data_tx(ifidx, 1u) : 0;
}
