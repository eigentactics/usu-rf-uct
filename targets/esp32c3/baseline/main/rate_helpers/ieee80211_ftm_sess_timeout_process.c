/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"

extern struct ftm_resp_session *ftm_get_resp_session_by_cookie(uint32_t);
extern void ftm_free_resp_session(struct ftm_resp_session *);

/* NET80211_TIMER_FTM_SESS_TIMEOUT: the session timer's argument is the cookie. */
void ieee80211_ftm_sess_timeout_process(uint32_t cookie)
{
    struct ftm_resp_session *session = ftm_get_resp_session_by_cookie(cookie);
    if (session != NULL)
        ftm_free_resp_session(session);
}
