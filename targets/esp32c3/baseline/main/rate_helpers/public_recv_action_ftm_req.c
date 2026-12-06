/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ftm_is_responder_supported(void);
extern struct ftm_resp_session *ftm_get_resp_session_for_peer(const uint8_t *);
extern void ftm_free_resp_session(struct ftm_resp_session *);
extern void ftm_send_initial_resp(void *, const uint8_t *,
                                  const struct ieee80211_ftm_params *);
extern void ftm_session_timeout(void *);
extern void ftm_send_msmt_pkt(void *);

static void reset_timer(void *timer)
{
    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
}

/*
 * Fine Timing Measurement Request (Public Action 32). body points at the
 * category byte: category, action, trigger, then optional elements. A
 * request with FTM Parameters starts a new session; otherwise a non-zero
 * trigger starts the next burst of the peer's session and a zero trigger
 * ends it.
 */
int public_recv_action_ftm_req(void *ni, const uint8_t *header,
                               const uint8_t *body, const uint8_t *end)
{
    if (!ftm_is_responder_supported())
        return 0;

    const struct ieee80211_ftm_params *params = NULL;
    const uint8_t *ie = body + 3;

    for (;;) {
        uintptr_t remaining = (uintptr_t)end - (uintptr_t)ie;
        if (remaining <= 1)
            break;

        unsigned length = ie[1];
        unsigned id = ie[0];
        if (remaining < length + 2u) {
            wifi_log(1, 32, 1, "Invalid IE length - %d for IE Tagged 0x%x", (int)length, id);
            break;
        }

        switch (id) {
        case IEEE80211_ELEMID_FTM_PARAMS:
            params = (const struct ieee80211_ftm_params *)(ie + 2);
            break;
        case 38:    /* Measurement Request (LCI/civic) */
        case 221:   /* vendor specific */
        case 255:   /* element ID extension */
            break;
        default:
            wifi_log(1, 32, 1, "Unknown Element Id - 0x%x!", id);
            break;
        }

        ie += 2u + ie[1];
    }

    const uint8_t *peer = header + 10;  /* addr2 */
    struct ftm_resp_session *session = ftm_get_resp_session_for_peer(peer);

    if (params != NULL) {
        if (session != NULL)
            ftm_free_resp_session(session);
        ftm_send_initial_resp(ni, peer, params);
        return 0;
    }

    if (session == NULL)
        return 0;

    void *timeout_timer = session->session_timer;
    reset_timer(timeout_timer);
    g_osi_funcs_p->_timer_setfn(timeout_timer, (void *)ftm_session_timeout,
                                (void *)(uintptr_t)session->cookie);

    if (body[2] == 0) {     /* trigger 0: stop */
        ftm_free_resp_session(session);
        return 0;
    }

    session->ftms_left = session->ftms_per_burst;
    if (session->bursts_left != 0) {
        uint32_t delay = (uint32_t)session->burst_period * 100u + 500u;
        g_osi_funcs_p->_timer_arm(timeout_timer, delay, 0);
    }

    void *measurement_timer = session->msmt_timer;
    reset_timer(measurement_timer);
    g_osi_funcs_p->_timer_setfn(measurement_timer, (void *)ftm_send_msmt_pkt,
                                (void *)(uintptr_t)session->cookie);
    g_osi_funcs_p->_timer_arm_us(measurement_timer, session->min_delta_us, 0);

    return 0;
}
