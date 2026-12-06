/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern void trcAmpduSetState(struct trc *, uint8_t);
extern void rcClearCurAMPDUSched(struct trc *);
extern uint32_t trc_onAmpduOp(struct trc *, uint32_t, uint32_t);

void trcResumeAmpdu(struct trc *trc)
{
    uint8_t index = (uint8_t)(trc_ctl.ampdu_resume_idx - 2);

    trc->ampdu_rate = trc->sched_table[index].tries[0].rate;
    trcAmpduSetState(trc, TRC_TX_AMPDU_RESUMING);
    trc->tx_ampdu_state = TRC_TX_AMPDU_RESUMING;
    rcClearCurAMPDUSched(trc);

    for (uint32_t tid = 0; tid < 8; ++tid) {
        if ((trc->ampdu_tid_mask >> tid) & 1u)
            (void)trc_onAmpduOp(trc, TRC_AMPDU_OP_ADD, tid);
    }
}
