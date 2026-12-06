/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

extern int ieee80211_send_action(void *, uint32_t, uint32_t, void *);
extern void ftm_send_request(void *);
extern void ftm_request_timeout(void *);

/*
 * NET80211_TIMER_SEND_FTMR: trigger the next burst, then wait one burst
 * period for the next trigger or, after the last burst, one burst
 * duration for the session timeout.
 */
void ieee80211_send_ftmr_process(struct ftm_initiator_session *arg)
{
    struct ftm_initiator_session *session = s_ftm_initiator;
    if (session == NULL || session != arg)
        return;
    if (session->state != FTM_INITIATOR_RUNNING)
        return;

    void *ni = session->ni;
    if (ni == NULL)
        return;

    (void)ieee80211_send_action(ni, IEEE80211_ACTION_CAT_PUBLIC,
                                IEEE80211_ACTION_PUBLIC_FTM_REQUEST,
                                (void *)(uintptr_t)FTM_REQ_TRIGGER);

    uint32_t count = session->bursts_left - 1u;
    session->bursts_left = count;

    void *timer = count != 0u ? ftmr_timer : ftm_req_expiry_timer;
    void (*callback)(void *) = count != 0u ? ftm_send_request : ftm_request_timeout;

    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
    g_osi_funcs_p->_timer_setfn(timer, (void *)callback, session);

    if (count != 0u)
        g_osi_funcs_p->_timer_arm(timer, session->burst_period * 100u + 1u, 0u);
    else
        g_osi_funcs_p->_timer_arm_us(timer, session->burst_duration_us, 0u);
}
