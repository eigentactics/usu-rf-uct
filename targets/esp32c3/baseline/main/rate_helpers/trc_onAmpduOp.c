/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern uint32_t trcAmpduSetState(struct trc *, uint8_t);

/*
 * Void in the original, but ic_ampdu_op and trcResumeAmpdu/trcStopAmpdu pass
 * its a0 on (retail tail-returns it up to the wdev_funcs_init table). Retail
 * never writes a0 except through the trcAmpduSetState call, so it leaves the
 * trc pointer, or that call's a0 on the ADD path that stops A-MPDU.
 */

uint32_t trc_onAmpduOp(struct trc *trc, uint8_t op, uint8_t tid)
{
    volatile struct trc *p = trc;
    uint32_t a0 = (uint32_t)(uintptr_t)trc;
    uint8_t state;

    if (p->phy_mode <= TRC_PHY_11G)
        return a0;

    switch (op) {
    case TRC_AMPDU_OP_ADD: {
        uint32_t mask = UINT32_C(1) << (tid & 31u);

        p->ampdu_flags = (uint8_t)(p->ampdu_flags | TRC_AMPDU_ON);
        p->ampdu_tid_mask = (uint8_t)(p->ampdu_tid_mask | mask);

        state = p->tx_ampdu_state;
        if (state == TRC_TX_AMPDU_OPERATIONAL || state == TRC_TX_AMPDU_RESUMING) {
            uint8_t started;

            p->tid_ampdu_state[tid] = TRC_TX_AMPDU_OPERATIONAL;
            started = p->ampdu_tid_started;
            p->tx_ampdu_state = TRC_TX_AMPDU_OPERATIONAL;
            p->ampdu_tid_started = (uint8_t)(started | mask);
        }

        if (p->rssi > 16 || (uint8_t)(p->ack_snr_avg - 17) <= 109) {
            p->rssi = TRC_AMPDU_RSSI_RESET;
            return a0;
        }

        a0 = trcAmpduSetState(trc, TRC_TX_AMPDU_STOPPED);
        p->tx_ampdu_state = TRC_TX_AMPDU_STOPPED;
        p->rssi = TRC_AMPDU_RSSI_RESET;
        break;
    }

    case TRC_AMPDU_OP_DEL: {
        uint32_t mask = UINT32_C(1) << (tid & 31u);

        p->ampdu_tid_mask = (uint8_t)(p->ampdu_tid_mask & ~mask);
        break;
    }

    case TRC_AMPDU_OP_STOP:
        break;

    default:
        return a0;
    }

    p->tid_ampdu_state[tid] = TRC_TX_AMPDU_IDLE;
    state = p->tx_ampdu_state;
    if (state == TRC_TX_AMPDU_STOPPED || state == TRC_TX_AMPDU_RESUMING)
        p->tx_ampdu_state = TRC_TX_AMPDU_IDLE;
    return a0;
}
