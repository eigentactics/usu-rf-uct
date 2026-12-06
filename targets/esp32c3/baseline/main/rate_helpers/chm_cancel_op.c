/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/chm.h"
#include "net80211/osi_funcs.h"

extern void chm_end_op(int);

void chm_cancel_op(void)
{
    struct chm_state *chm = g_chm;

    if (chm->op.chan.primary != UINT8_MAX) {
        g_osi_funcs_p->_timer_disarm(chm->min_timer);

        /* The first call may change either global pointer. */
        chm = g_chm;
        g_osi_funcs_p->_timer_disarm(chm->max_timer);

        chm_end_op(4);
    }

    chm = g_chm;
    if (chm->lock_cancel_cb != 0)
        chm->lock_cancel_cb(chm->lock_cancel_ctx, 4);
}
