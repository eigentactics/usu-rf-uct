/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

void ftm_responder_cleanup(void)
{
    for (size_t i = 0; i < FTM_RESP_MAX_SESSIONS; ++i) {
        if (ftm_resp_ctx[i] == NULL)
            continue;

        g_osi_funcs_p->_timer_disarm(ftm_resp_ctx[i]->msmt_timer);
        g_osi_funcs_p->_timer_done(ftm_resp_ctx[i]->msmt_timer);
        g_osi_funcs_p->_timer_disarm(ftm_resp_ctx[i]->session_timer);
        g_osi_funcs_p->_timer_done(ftm_resp_ctx[i]->session_timer);

        void (*release)(void *) = g_osi_funcs_p->_free;
        struct ftm_resp_session *session = ftm_resp_ctx[i];
        session->cookie = 0;
        release(session);
        ftm_resp_ctx[i] = NULL;
    }
}
