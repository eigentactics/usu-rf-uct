/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

extern void ftm_initiator_post_event(uint32_t);

__attribute__((weak)) void ftm_initiator_cleanup(void)
{
    if (s_ftm_initiator != NULL) {
        g_osi_funcs_p->_timer_disarm(ftmr_timer);
        g_osi_funcs_p->_timer_done(ftmr_timer);
        g_osi_funcs_p->_timer_disarm(ftm_req_expiry_timer);
        g_osi_funcs_p->_timer_done(ftm_req_expiry_timer);

        ftm_initiator_post_event(FTM_STATUS_USER_TERM);
        g_osi_funcs_p->_free(s_ftm_initiator);
        s_ftm_initiator = NULL;
    }

    if (g_ftm_report_data != NULL) {
        g_osi_funcs_p->_free(g_ftm_report_data);
        g_ftm_report_data = NULL;
    }
}
