/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

extern struct ftm_resp_session *ftm_get_resp_session_by_cookie(uint32_t);
extern int ieee80211_send_action(void *, uint32_t, uint32_t, void *);
extern void ftm_send_msmt_pkt(void *);

/*
 * NET80211_TIMER_TX_FTM_MSMT: send the next FTM of the current burst and
 * re-arm the measurement timer until the burst is done.
 */
void ieee80211_tx_ftm_msmt_process(uint32_t cookie)
{
    struct ftm_resp_session *session = ftm_get_resp_session_by_cookie(cookie);
    if (session == NULL)
        return;

    struct net80211_node *ni = session->ni;
    if (ni == NULL)
        return;

    _Alignas(16) struct ftm_resp_action_args action = { .session = session };

    /* The first FTM of a burst carries the TSF synchronization element. */
    if (session->ftms_left == session->ftms_per_burst)
        action.include_tsf_sync = 1;

    (void)ieee80211_send_action(ni, IEEE80211_ACTION_CAT_PUBLIC,
                                IEEE80211_ACTION_PUBLIC_FTM, &action);

    uint32_t remaining = session->ftms_left - UINT32_C(1);
    session->ftms_left = remaining;

    if (remaining == 0 || remaining > INT32_MAX) {
        uint32_t bursts = session->bursts_left;
        if (bursts != 0)
            session->bursts_left = bursts - UINT32_C(1);
        return;
    }

    void *timer = session->msmt_timer;
    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
    g_osi_funcs_p->_timer_setfn(timer, (void *)ftm_send_msmt_pkt,
                                (void *)(uintptr_t)cookie);
    g_osi_funcs_p->_timer_arm_us(timer, session->min_delta_us, 0);
}
