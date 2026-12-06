/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern void trcAmpduSetState(struct trc *, uint8_t);
extern void rcClearCurSched(struct trc *);
extern uint32_t trc_onAmpduOp(struct trc *, uint32_t, uint32_t);

void trcStopAmpdu(struct trc *trc)
{
    uint8_t index = (uint8_t)(trc_ctl.ampdu_floor_idx - 1);

    trcAmpduSetState(trc, TRC_TX_AMPDU_STOPPED);
    trc->tx_ampdu_state = TRC_TX_AMPDU_STOPPED;
    trc->cur_sched = &trc->sched_table[index];

    rcClearCurSched(trc);

    for (uint32_t tid = 0; tid < 8; ++tid) {
        if ((trc->ampdu_tid_mask >> tid) & 1u)
            (void)trc_onAmpduOp(trc, TRC_AMPDU_OP_STOP, tid);
    }
}
