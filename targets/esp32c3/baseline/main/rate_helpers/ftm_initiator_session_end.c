/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>
#include "net80211/ftm.h"
#include "net80211/ic.h"
#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern int offchan_roc_req(struct offchan_roc_req *, uint32_t);
extern void pm_wake_done(void);
extern void ic_rx_enable_bssid_check(uint32_t);
extern int ftm_parse_data(void);
extern void ftm_initiator_post_event(uint32_t);

/* End the initiator session and report the parsed measurements. */
void ftm_initiator_session_end(void)
{
    const struct ftm_initiator_session *session = s_ftm_initiator;
    if (session == NULL)
        return;

    const struct net80211_vap *sta = (const struct net80211_vap *)g_ic.sta_vif;

    if (session->offchan != 0) {
        _Alignas(4) struct offchan_roc_req request;
        memset(&request, 0, sizeof request);   /* OFFCHAN_ROC_CANCEL */
        (void)offchan_roc_req(&request, OFFCHAN_TRIGGER_FTM);
    } else {
        pm_wake_done();
        if (sta != NULL && sta->bss != NULL)
            ic_rx_enable_bssid_check(0);
    }

    g_osi_funcs_p->_timer_disarm(ftmr_timer);
    g_osi_funcs_p->_timer_done(ftmr_timer);
    g_osi_funcs_p->_timer_disarm(ftm_req_expiry_timer);
    g_osi_funcs_p->_timer_done(ftm_req_expiry_timer);

    ftm_initiator_post_event((uint32_t)ftm_parse_data());
    g_osi_funcs_p->_free(s_ftm_initiator);
    s_ftm_initiator = NULL;
}
