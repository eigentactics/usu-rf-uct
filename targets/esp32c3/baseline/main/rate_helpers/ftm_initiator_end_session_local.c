/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/ftm.h"

extern void ftm_initiator_session_abort(uint32_t);
extern int ieee80211_send_action(void *, uint32_t, uint32_t, void *);

int ftm_initiator_end_session_local(void)
{
    const struct ftm_initiator_session *session = s_ftm_initiator;

    if (session == NULL)
        return 0;

    uint32_t state = session->state;
    if (state == FTM_INITIATOR_IDLE)
        return 0;

    if (state == FTM_INITIATOR_RUNNING)
        (void)ieee80211_send_action(session->ni, IEEE80211_ACTION_CAT_PUBLIC,
                                    IEEE80211_ACTION_PUBLIC_FTM_REQUEST,
                                    (void *)(uintptr_t)FTM_REQ_STOP);
    else
        ftm_initiator_session_abort(FTM_STATUS_USER_TERM);

    return 0;
}
