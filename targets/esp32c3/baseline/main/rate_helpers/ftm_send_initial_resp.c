/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/action.h"
#include "net80211/ftm.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"

extern int cnx_is_any_node_connecting(void);
extern struct ftm_resp_session *
ftm_create_responder_session(uint8_t *, const uint8_t *,
                             const struct ieee80211_ftm_params *);
extern int ieee80211_send_action(void *, uint32_t, uint32_t, void *);
extern uint32_t ftm_burst_dur_to_usec(uint8_t);
extern void ftm_session_timeout(void *);
extern void ftm_send_msmt_pkt(void *);

/* Retry delay, in seconds, offered when a request is refused. */
#define FTM_RESP_RETRY_SECONDS 2u

/*
 * Answer a new FTM Request: refuse it while a station is connecting or
 * when no session can be created, otherwise send the initial FTM with
 * the accepted parameters and, for ASAP, start the first burst at once.
 */
void ftm_send_initial_resp(struct net80211_node *ni, const uint8_t *peer,
                           const struct ieee80211_ftm_params *request)
{
    struct ftm_resp_action_args args = { .include_params = 1 };
    void *(*volatile copy_peer)(void *, const void *, size_t) = memcpy;
    struct ftm_resp_session *session;
    uint8_t *expiry_timer;
    uint8_t status;

    copy_peer(args.peer, peer, sizeof(args.peer));

    if (cnx_is_any_node_connecting()) {
        args.status = FTM_STATUS_IND_FAILED;
        args.status_value = FTM_RESP_RETRY_SECONDS;
        ieee80211_send_action(ni, IEEE80211_ACTION_CAT_PUBLIC,
                              IEEE80211_ACTION_PUBLIC_FTM, &args);
        return;
    }

    session = ftm_create_responder_session(&args.status, peer, request);
    status = args.status;
    if (status != FTM_STATUS_IND_SUCCESSFUL) {
        if (status != 0) {
            if (status == FTM_STATUS_IND_FAILED)
                args.status_value = FTM_RESP_RETRY_SECONDS;
            ieee80211_send_action(ni, IEEE80211_ACTION_CAT_PUBLIC,
                                  IEEE80211_ACTION_PUBLIC_FTM, &args);
        }
        return;
    }

    expiry_timer = session->session_timer;
    session->ni = ni;
    g_osi_funcs_p->_timer_disarm(expiry_timer);
    g_osi_funcs_p->_timer_done(expiry_timer);
    g_osi_funcs_p->_timer_setfn(expiry_timer, (void *)ftm_session_timeout,
                                (void *)(uintptr_t)session->cookie);

    args.session = session;
    args.include_tsf_sync = 1;

    if (request->asap & FTM_ASAP) {
        uint32_t burst_ms = ftm_burst_dur_to_usec(session->burst_duration) / 1000u;
        uint32_t period_ms = (uint32_t)session->burst_period * 100u;
        uint32_t timeout_ms = (period_ms >= burst_ms ? period_ms : burst_ms) + 500u;
        uint8_t *measurement_timer = session->msmt_timer;

        g_osi_funcs_p->_timer_arm(expiry_timer, timeout_ms, 0);
        ieee80211_send_action(ni, IEEE80211_ACTION_CAT_PUBLIC,
                              IEEE80211_ACTION_PUBLIC_FTM, &args);

        session->ftms_left -= 1u;
        g_osi_funcs_p->_timer_disarm(measurement_timer);
        g_osi_funcs_p->_timer_done(measurement_timer);
        g_osi_funcs_p->_timer_setfn(measurement_timer, (void *)ftm_send_msmt_pkt,
                                    (void *)(uintptr_t)session->cookie);
        g_osi_funcs_p->_timer_arm_us(measurement_timer, session->min_delta_us, 0);
    } else {
        ieee80211_send_action(ni, IEEE80211_ACTION_CAT_PUBLIC,
                              IEEE80211_ACTION_PUBLIC_FTM, &args);
    }

    session->request_time = ni->rx_timestamp;
}
