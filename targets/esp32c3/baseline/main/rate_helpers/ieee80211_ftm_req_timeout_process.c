/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"

extern void ftm_initiator_session_end(void);
extern void ftm_initiator_session_abort(uint32_t);
extern int ftm_initiator_start_session(struct ftm_initiator_session *);

/*
 * NET80211_TIMER_FTM_REQ_TIMEOUT: a running session ends after its last
 * burst; a negotiation is retried on the home channel up to three
 * requests, then reported as FTM_STATUS_NO_RESPONSE.
 */
void ieee80211_ftm_req_timeout_process(void)
{
    struct ftm_initiator_session *ctx = s_ftm_initiator;

    if (ctx == NULL)
        return;

    uint32_t state = ctx->state;

    if (state == FTM_INITIATOR_RUNNING) {
        if (ctx->bursts_left == 0u)
            ftm_initiator_session_end();
        return;
    }

    if (state != FTM_INITIATOR_NEGOTIATING)
        return;

    if (ctx->offchan != 0u || ctx->request_count > 2u) {
        ftm_initiator_session_abort(FTM_STATUS_NO_RESPONSE);
        return;
    }

    ctx->state = FTM_INITIATOR_IDLE;

    if (ftm_initiator_start_session(ctx) != 0)
        ftm_initiator_session_abort(FTM_STATUS_FAIL);
}
