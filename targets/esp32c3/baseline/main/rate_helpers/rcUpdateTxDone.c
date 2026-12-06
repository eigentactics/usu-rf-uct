/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/esf_buf.h"
#include "pp/trc.h"
#include "pp/wdev.h"

extern uint8_t g_mesh_is_started;
extern void rcUpdateAckSnr(struct trc *, int8_t);
extern void rcTxUpdatePer(struct trc *, uint8_t);

/* esf_txdesc.tx_status values: acknowledged, and the two retry-limit
   drop reasons lmacDiscardMSDU() records (short, long). */
#define RC_TX_STATUS_ACKED     1u
#define RC_TX_STATUS_SHORT_LIM 2u
#define RC_TX_STATUS_LONG_LIM  3u

void rcUpdateTxDone(struct trc *trc, const struct esf_txdesc *tx, uint32_t unused)
{
    (void)unused;

    if (trc == NULL)
        return;

    const uint8_t flags = trc->rc_flags;
    if ((flags & TRC_RC_DEFAULT) != 0)
        return;

    const struct rc_sched *sent = tx->sched;
    if (sent != trc->cur_sched || (flags & TRC_RC_FIX_AMPDU_RATE) != 0)
        return;

    trc->tx_done_count++;

    const uint8_t status = tx->tx_status;
    if (status == RC_TX_STATUS_ACKED) {
        if ((trc->ampdu_flags & TRC_HOLD_ACK_SNR) == 0) {
            const uint8_t sum = (uint8_t)(tx->ack_snr + wDevCtrl.rssi_offset);
            const int snr = sum < 128u ? (int)sum : (int)sum - 256;
            rcUpdateAckSnr(trc, (int8_t)snr);
        }
        rcTxUpdatePer(trc, tx->rate_attempts);
    } else if (status == RC_TX_STATUS_SHORT_LIM || status == RC_TX_STATUS_LONG_LIM) {
        const uint8_t mesh_started = g_mesh_is_started;
        uint8_t retries = sent->retry_limit;

        if (mesh_started != 0 && retries > 11u)
            retries = 11u;

        rcTxUpdatePer(trc, retries);
    }
}
