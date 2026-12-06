/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ftm.h"

extern int ftm_initiator_negotiate_session(struct ftm_initiator_session *);
extern void ftm_initiator_session_abort(uint32_t);

/* roc_op_start() calls this once the off-channel dwell has started. */
int ftm_initiator_offchan_negotiate_sess(void)
{
    struct ftm_initiator_session *session = s_ftm_initiator;
    if (session == NULL)
        return -1;

    int result = ftm_initiator_negotiate_session(session);
    if (result != 0)
        ftm_initiator_session_abort(FTM_STATUS_FAIL);

    return result;
}
