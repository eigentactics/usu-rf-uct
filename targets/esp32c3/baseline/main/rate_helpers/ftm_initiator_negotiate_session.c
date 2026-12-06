/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

extern void pm_wake_up(void);
extern int ieee80211_send_action(void *, uint32_t, uint32_t, void *);
extern void ftm_request_timeout(void *);

/* Send the initial FTM Request (with FTM Parameters) and wait 500 ms. */
int ftm_initiator_negotiate_session(struct ftm_initiator_session *session)
{
    pm_wake_up();
    (void)ieee80211_send_action(session->ni, IEEE80211_ACTION_CAT_PUBLIC,
                                IEEE80211_ACTION_PUBLIC_FTM_REQUEST,
                                (void *)(uintptr_t)FTM_REQ_INITIAL);
    session->request_count = (uint8_t)(session->request_count + 1u);

    g_osi_funcs_p->_timer_disarm(ftm_req_expiry_timer);
    g_osi_funcs_p->_timer_done(ftm_req_expiry_timer);
    g_osi_funcs_p->_timer_setfn(ftm_req_expiry_timer,
                                (void *)ftm_request_timeout, session);
    g_osi_funcs_p->_timer_arm(ftm_req_expiry_timer, 500, 0);

    s_ftm_initiator->state = FTM_INITIATOR_NEGOTIATING;
    return 0;
}
