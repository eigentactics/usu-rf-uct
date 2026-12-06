/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

void ftm_free_resp_session(struct ftm_resp_session *session)
{
    for (unsigned i = 0; i < FTM_RESP_MAX_SESSIONS; ++i) {
        if (ftm_resp_ctx[i] == session) {
            ftm_resp_ctx[i] = NULL;
            break;
        }
    }

    g_osi_funcs_p->_timer_disarm(session->msmt_timer);
    g_osi_funcs_p->_timer_done(session->msmt_timer);
    g_osi_funcs_p->_timer_disarm(session->session_timer);
    g_osi_funcs_p->_timer_done(session->session_timer);

    struct wifi_osi_funcs *osi = g_osi_funcs_p;
    session->cookie = 0;
    session->ni = NULL;

    osi->_free(session);
}
