/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "pp/esf_buf.h"
#include "pp/trc.h"

extern void trcResumeAmpdu(struct trc *);

void trc_onPPTxDone(struct trc *trc, const struct esf_buf *eb)
{
    if (trc == NULL || (trc->rc_flags & (TRC_RC_DEFAULT | TRC_RC_FIX_RATE)) != 0 ||
        (trc->ampdu_flags & TRC_AMPDU_ON) == 0)
        return;

    /* txdesc word 1 bits 3:0: the frame's TID. */
    if (trc->tid_ampdu_state[eb->txdesc->word1 & 0x0fu] != TRC_TX_AMPDU_IDLE)
        return;

    if ((int)trc->cur_sched->index < (int)trc_ctl.ampdu_resume_idx - 1)
        trcResumeAmpdu(trc);
}
